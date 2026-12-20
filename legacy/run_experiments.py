import argparse
import csv
import json
import os
import re
import time
import urllib.request

import gymnasium as gym
import numpy as np
from gymnasium import spaces
from mininet.link import TCLink
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.topo import Topo
from stable_baselines3 import DQN, PPO


class ScalableStarTopo(Topo):
    def build(self, n_hosts=5):
        s1 = self.addSwitch("s1", protocols="OpenFlow13")
        for i in range(1, n_hosts + 1):
            h = self.addHost(f"h{i}", ip=f"10.0.0.{i}/24")
            self.addLink(h, s1, cls=TCLink, bw=10)


class SDNPerHostEnv(gym.Env):
    """Per-host SDN control: 0=Allow, 1=Throttle 50%, 2=Throttle 80%, 3=Quarantine."""

    def __init__(self, algo_name="cppo", scenario="mixed", n_hosts=5, sweeps_per_ep=15, binary_only=False, log_csv=None):
        super().__init__()
        self.algo_name = algo_name
        self.scenario = scenario
        self.n_hosts = n_hosts
        self.sweeps_per_ep = sweeps_per_ep
        self.binary_only = binary_only
        self.log_csv = log_csv

        # h1 is server; h2..h_n are clients/attackers
        self.monitored_ports = [str(i) for i in range(2, n_hosts + 1)]
        self.host_ips = {str(i): f"10.0.0.{i}" for i in range(2, n_hosts + 1)}
        # Last ~40% of hosts are attackers
        n_atk = max(1, (n_hosts - 1) // 2)
        self.attackers = set(self.monitored_ports[-n_atk:])

        self.observation_space = spaces.Box(low=0.0, high=1.0, shape=(5,), dtype=np.float32)
        self.action_space = spaces.Discrete(2 if binary_only else 4)

        self.net = None
        self.ep = 0
        self.sweep_count = 0
        self.host_idx = 0
        self.lam = 0.8
        self.cost_limit = 0.12
        self.current_actions = {p: 0 for p in self.monitored_ports}
        self.stats_cache = {}

        if self.log_csv:
            with open(self.log_csv, "w", newline="") as f:
                csv.writer(f).writerow(["episode", "reward", "mitigation_ratio", "fpr", "benign_rtt_ms", "lambda"])

    def _start_net(self):
        os.system("mn -c > /dev/null 2>&1")
        self.net = Mininet(topo=ScalableStarTopo(n_hosts=self.n_hosts), switch=OVSSwitch, controller=None, link=TCLink)
        self.net.addController("c0", controller=RemoteController, ip="127.0.0.1", port=6633)
        self.net.start()
        time.sleep(2)
        self.net.pingAll()
        self.net.get("h1").cmd("iperf3 -s -D")

    def _post(self, path, payload):
        req = urllib.request.Request(
            f"http://127.0.0.1:8080{path}",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req, timeout=1)
        except Exception:
            pass

    def _refresh_stats(self):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8080/stats", timeout=1) as r:
                self.stats_cache = json.loads(r.read().decode())
        except Exception:
            self.stats_cache = {}

    def _apply_action(self, port, act):
        iface = f"s1-eth{port}"
        ip = self.host_ips[port]
        self._post("/quarantine", {"ip": ip, "block": False})
        if act == 0:
            os.system(f"ovs-vsctl set interface {iface} ingress_policing_rate=0")
        elif act == 1:
            os.system(f"ovs-vsctl set interface {iface} ingress_policing_rate=5000")
        elif act == 2:
            os.system(f"ovs-vsctl set interface {iface} ingress_policing_rate=2000")
        elif act == 3:
            os.system(f"ovs-vsctl set interface {iface} ingress_policing_rate=0")
            self._post("/quarantine", {"ip": ip, "block": True})

    def _get_host_obs(self, port):
        s = self.stats_cache.get(port, {})
        rx_pps = s.get("rx_pps", 0.0)
        rx_bps = s.get("rx_bps", 0.0)
        tx_pps = s.get("tx_pps", 0.0)
        bpp = (rx_bps / 8.0) / max(rx_pps, 1.0)
        return np.array([
            min(rx_pps / 5000.0, 1.0),
            min((rx_bps / 1000.0) / 10000.0, 1.0),
            min(tx_pps / 5000.0, 1.0),
            min(bpp / 1500.0, 1.0),
            self.current_actions[port] / 3.0,
        ], dtype=np.float32)

    def _measure_benign_rtt(self):
        out = self.net.get("h2").cmd("ping -c 1 -W 1 10.0.0.1")
        m = re.search(r"time=([\d.]+)\s*ms", out)
        return float(m.group(1)) if m else 500.0

    def _start_traffic(self, scen):
        for i in range(2, self.n_hosts + 1):
            p = str(i)
            h = self.net.get(f"h{i}")
            if p not in self.attackers:
                if scen == "flash_crowd" and i == 2:
                    h.cmd("iperf3 -c 10.0.0.1 -t 40 -b 6M > /dev/null 2>&1 &")
                else:
                    h.cmd("iperf3 -c 10.0.0.1 -t 40 -b 2M > /dev/null 2>&1 &")
            else:
                if scen == "pulsing":
                    h.cmd("bash -c 'for k in {1..6}; do timeout 2 hping3 -2 -p 80 -i u500 10.0.0.1; sleep 2; done' > /dev/null 2>&1 &")
                else:
                    h.cmd("hping3 -S -p 80 -i u500 10.0.0.1 > /dev/null 2>&1 &")

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        if self.net is None:
            self._start_net()
        else:
            for p in self.monitored_ports:
                self._apply_action(p, 0)
                self.current_actions[p] = 0
            for i in range(2, self.n_hosts + 1):
                self.net.get(f"h{i}").cmd("pkill -f iperf3; pkill -f hping3")

        self.ep += 1
        self.sweep_count = 0
        self.host_idx = 0
        self.ep_rewards, self.ep_mit, self.ep_fpr, self.ep_rtt = [], [], [], []

        scen = self.scenario
        if scen == "mixed":
            scen = ["volumetric", "pulsing", "flash_crowd"][self.ep % 3]
        self._start_traffic(scen)
        time.sleep(1.5)
        self._refresh_stats()
        return self._get_host_obs(self.monitored_ports[0]), {}

    def step(self, action):
        act = int(action)
        if self.binary_only:
            act = 3 if act == 1 else 0

        port = self.monitored_ports[self.host_idx]
        self.current_actions[port] = act
        self._apply_action(port, act)

        is_attacker = port in self.attackers
        if is_attacker:
            reward = 1.0 if act >= 2 else (-0.5 if act == 1 else -1.5)
            cost = 0.0
        else:
            cost = 1.0 if act >= 1 else 0.0
            reward = 0.5 if act == 0 else -(self.lam if self.algo_name == "cppo" else 1.5) * cost

        self.ep_rewards.append(reward)
        self.host_idx = (self.host_idx + 1) % len(self.monitored_ports)
        done = False

        if self.host_idx == 0:
            self.sweep_count += 1
            time.sleep(1.0)
            self._refresh_stats()
            rtt = self._measure_benign_rtt()
            mit = sum(1 for p in self.attackers if self.current_actions[p] >= 2) / len(self.attackers)
            benign_ports = [p for p in self.monitored_ports if p not in self.attackers]
            fpr = sum(1 for p in benign_ports if self.current_actions[p] >= 1) / len(benign_ports)
            self.ep_mit.append(mit)
            self.ep_fpr.append(fpr)
            self.ep_rtt.append(rtt)

            if self.sweep_count >= self.sweeps_per_ep:
                done = True
                avg_fpr = float(np.mean(self.ep_fpr))
                if self.algo_name == "cppo":
                    self.lam = max(0.0, min(2.5, self.lam + 0.1 * (avg_fpr - self.cost_limit)))
                if self.log_csv:
                    with open(self.log_csv, "a", newline="") as f:
                        csv.writer(f).writerow([
                            self.ep,
                            round(float(np.sum(self.ep_rewards)), 3),
                            round(float(np.mean(self.ep_mit)), 3),
                            round(avg_fpr, 3),
                            round(float(np.mean(self.ep_rtt)), 2),
                            round(self.lam, 3),
                        ])

        next_obs = self._get_host_obs(self.monitored_ports[self.host_idx])
        return next_obs, float(reward), done, False, {}

    def close(self):
        if self.net:
            self.net.stop()
            os.system("mn -c > /dev/null 2>&1")
            self.net = None


def train_algo(algo, episodes=35):
    steps_per_ep = 15 * 4  # 15 sweeps x 4 monitored hosts
    total_steps = episodes * steps_per_ep
    binary = algo == "binary_ppo"
    env = SDNPerHostEnv(algo_name=algo, scenario="mixed", n_hosts=5, sweeps_per_ep=15, binary_only=binary, log_csv=f"train_{algo}.csv")
    try:
        if algo == "dqn":
            model = DQN("MlpPolicy", env, learning_rate=5e-4, buffer_size=5000, learning_starts=120, batch_size=32, verbose=1)
        else:
            model = PPO("MlpPolicy", env, gamma=0.1, n_steps=60, batch_size=30, learning_rate=1e-3, ent_coef=0.01, verbose=1)
        model.learn(total_timesteps=total_steps)
        model.save(f"model_{algo}")
    finally:
        env.close()


def static_policy(obs):
    # obs[0] = rx_pps / 5000.0 -> threshold at 1500 pps (0.30)
    return 3 if obs[0] > 0.30 else 0


def evaluate_all(eval_eps=3):
    with open("eval_results.csv", "w", newline="") as f:
        csv.writer(f).writerow(["algo", "scenario", "n_hosts", "mitigation_ratio", "fpr", "benign_rtt_ms", "infer_ms"])

    algos = ["static", "dqn", "binary_ppo", "cppo"]
    scenarios = [("volumetric", 5), ("pulsing", 5), ("flash_crowd", 5), ("volumetric", 9)]

    for algo in algos:
        model = None
        if algo == "dqn" and os.path.exists("model_dqn.zip"):
            model = DQN.load("model_dqn")
        elif algo in ("binary_ppo", "cppo") and os.path.exists(f"model_{algo}.zip"):
            model = PPO.load(f"model_{algo}")
        elif algo != "static":
            print(f"Skipping {algo} (model not found)")
            continue

        for scen, n_hosts in scenarios:
            env = SDNPerHostEnv(algo_name=algo, scenario=scen, n_hosts=n_hosts, sweeps_per_ep=10, binary_only=(algo == "binary_ppo"))
            try:
                all_mit, all_fpr, all_rtt, all_inf = [], [], [], []
                for _ in range(eval_eps):
                    obs, _ = env.reset()
                    done = False
                    while not done:
                        t0 = time.perf_counter()
                        if algo == "static":
                            act = static_policy(obs)
                        else:
                            act, _ = model.predict(obs, deterministic=True)
                        all_inf.append((time.perf_counter() - t0) * 1000.0)
                        obs, _, done, _, _ = env.step(act)
                    all_mit.append(np.mean(env.ep_mit))
                    all_fpr.append(np.mean(env.ep_fpr))
                    all_rtt.append(np.mean(env.ep_rtt))

                with open("eval_results.csv", "a", newline="") as f:
                    csv.writer(f).writerow([
                        algo, scen, n_hosts,
                        round(float(np.mean(all_mit)), 3),
                        round(float(np.mean(all_fpr)), 3),
                        round(float(np.mean(all_rtt)), 2),
                        round(float(np.mean(all_inf)), 3),
                    ])
            finally:
                env.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["train", "eval", "all"], default="all")
    parser.add_argument("--algo", choices=["dqn", "binary_ppo", "cppo"], default="cppo")
    parser.add_argument("--episodes", type=int, default=35)
    args = parser.parse_args()

    if args.mode == "train":
        train_algo(args.algo, args.episodes)
    elif args.mode == "eval":
        evaluate_all()
    else:
        for a in ["dqn", "binary_ppo", "cppo"]:
            train_algo(a, args.episodes)
        evaluate_all()

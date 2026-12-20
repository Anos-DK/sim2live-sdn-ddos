import csv
import json
import os
import re
import subprocess
import time
import urllib.request

import gymnasium as gym
import numpy as np
from gymnasium import spaces
from mininet.link import TCLink
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.topo import Topo
from stable_baselines3 import PPO


class StarSDNTopo(Topo):
    def build(self):
        s1 = self.addSwitch("s1", protocols="OpenFlow13")
        # h1=Server, h2-h3=Benign Clients, h4-h5=Attackers
        for i in range(1, 6):
            h = self.addHost(f"h{i}", ip=f"10.0.0.{i}/24")
            self.addLink(h, s1, cls=TCLink, bw=10)


class SDNGraduatedEnv(gym.Env):
    """Graduated mitigation: 0=Allow, 1=Throttle 50%, 2=Throttle 80%, 3=Quarantine."""

    def __init__(self, steps_per_ep=30):
        super().__init__()
        self.steps_per_ep = steps_per_ep
        self.monitored_ports = ["2", "3", "4", "5"]  # h2, h3 (benign), h4, h5 (attackers)
        self.host_ips = {"2": "10.0.0.2", "3": "10.0.0.3", "4": "10.0.0.4", "5": "10.0.0.5"}
        self.attackers = {"4", "5"}

        # 4 features per monitored host: [rx_pps, rx_kbps, tx_pps, current_action]
        self.observation_space = spaces.Box(low=0.0, high=1e6, shape=(16,), dtype=np.float32)
        self.action_space = spaces.MultiDiscrete([4, 4, 4, 4])

        self.net = None
        self.ep = 0
        self.step_count = 0
        self.lam = 1.0  # Lagrangian multiplier for QoS cost
        self.cost_limit = 0.15
        self.current_actions = [0, 0, 0, 0]

        with open("results_cppo.csv", "w", newline="") as f:
            csv.writer(f).writerow(
                ["episode", "reward", "mitigation_ratio", "fpr", "benign_rtt_ms", "lambda", "infer_ms"]
            )

    def _start_net(self):
        os.system("mn -c > /dev/null 2>&1")
        self.net = Mininet(topo=StarSDNTopo(), switch=OVSSwitch, controller=None, link=TCLink)
        self.net.addController("c0", controller=RemoteController, ip="127.0.0.1", port=6633)
        self.net.start()
        time.sleep(2)
        self.net.pingAll()  # Warm up ARP/MAC learning
        self.net.get("h1").cmd("iperf3 -s -D")

    def _apply_action(self, port, act):
        iface = f"s1-eth{port}"
        ip = self.host_ips[port]
        # Reset quarantine first
        self._post("/quarantine", {"ip": ip, "block": False})
        if act == 0:  # Allow
            os.system(f"ovs-vsctl set interface {iface} ingress_policing_rate=0")
        elif act == 1:  # Throttle 50% (5 Mbps)
            os.system(f"ovs-vsctl set interface {iface} ingress_policing_rate=5000")
        elif act == 2:  # Throttle 80% (2 Mbps)
            os.system(f"ovs-vsctl set interface {iface} ingress_policing_rate=2000")
        elif act == 3:  # Quarantine (Drop)
            os.system(f"ovs-vsctl set interface {iface} ingress_policing_rate=0")
            self._post("/quarantine", {"ip": ip, "block": True})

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

    def _get_obs(self):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8080/stats", timeout=1) as r:
                stats = json.loads(r.read().decode())
        except Exception:
            stats = {}
        obs = []
        for idx, p in enumerate(self.monitored_ports):
            s = stats.get(p, {})
            obs.extend([
                s.get("rx_pps", 0.0),
                s.get("rx_bps", 0.0) / 1000.0,
                s.get("tx_pps", 0.0),
                float(self.current_actions[idx]),
            ])
        return np.array(obs, dtype=np.float32)

    def _measure_benign_rtt(self):
        out = self.net.get("h2").cmd("ping -c 1 -W 1 10.0.0.1")
        m = re.search(r"time=([\d.]+)\s*ms", out)
        return float(m.group(1)) if m else 1000.0

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        if self.net is None:
            self._start_net()
        else:
            for p in self.monitored_ports:
                self._apply_action(p, 0)
            for i in range(2, 6):
                self.net.get(f"h{i}").cmd("pkill -f iperf3; pkill -f hping3")

        self.ep += 1
        self.step_count = 0
        self.ep_rewards, self.ep_mit, self.ep_fpr, self.ep_rtt = [], [], [], []

        # Start benign traffic (h2, h3) and DDoS traffic (h4, h5)
        self.net.get("h2").cmd("iperf3 -c 10.0.0.1 -t 40 -b 2M > /dev/null 2>&1 &")
        self.net.get("h3").cmd("iperf3 -c 10.0.0.1 -t 40 -b 2M > /dev/null 2>&1 &")
        self.net.get("h4").cmd("hping3 -S -p 80 --flood 10.0.0.1 > /dev/null 2>&1 &")
        self.net.get("h5").cmd("hping3 -2 -p 80 -i u1000 10.0.0.1 > /dev/null 2>&1 &")
        time.sleep(1.5)
        return self._get_obs(), {}

    def step(self, action):
        self.step_count += 1
        self.current_actions = list(action)
        for idx, p in enumerate(self.monitored_ports):
            self._apply_action(p, int(action[idx]))

        time.sleep(1.0)
        obs = self._get_obs()
        rtt = self._measure_benign_rtt()

        # Mitigation: attackers (ports 4,5) throttled/quarantined (action >= 2)
        mit = sum(1 for idx, p in enumerate(self.monitored_ports) if p in self.attackers and action[idx] >= 2) / 2.0
        # False Positive: benign hosts (ports 2,3) throttled/quarantined (action >= 1)
        fpr = sum(1 for idx, p in enumerate(self.monitored_ports) if p not in self.attackers and action[idx] >= 1) / 2.0
        qos_cost = fpr + min(rtt / 100.0, 1.0) * 0.5
        reward = (2.0 * mit) - self.lam * qos_cost

        self.ep_rewards.append(reward)
        self.ep_mit.append(mit)
        self.ep_fpr.append(fpr)
        self.ep_rtt.append(rtt)

        done = self.step_count >= self.steps_per_ep
        if done:
            avg_cost = float(np.mean(self.ep_fpr))
            self.lam = max(0.0, self.lam + 0.2 * (avg_cost - self.cost_limit))
            with open("results_cppo.csv", "a", newline="") as f:
                csv.writer(f).writerow([
                    self.ep,
                    round(float(np.sum(self.ep_rewards)), 3),
                    round(float(np.mean(self.ep_mit)), 3),
                    round(avg_cost, 3),
                    round(float(np.mean(self.ep_rtt)), 2),
                    round(self.lam, 3),
                    0.0,
                ])
        return obs, float(reward), done, False, {}

    def close(self):
        if self.net:
            self.net.stop()
            os.system("mn -c > /dev/null 2>&1")


if __name__ == "__main__":
    env = SDNGraduatedEnv(steps_per_ep=20)
    try:
        model = PPO("MlpPolicy", env, n_steps=40, batch_size=20, verbose=1)
        model.learn(total_timesteps=200)  # 10 episodes (~4-5 min sanity test)
        model.save("cppo_sdn_model")

        # Measure inference speed
        obs, _ = env.reset()
        t0 = time.perf_counter()
        for _ in range(100):
            model.predict(obs, deterministic=True)
        infer_ms = (time.perf_counter() - t0) * 10.0
        print(f"Done! Avg CPU inference time: {infer_ms:.3f} ms/decision")
    finally:
        env.close()

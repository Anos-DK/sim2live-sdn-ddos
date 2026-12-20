"""Live Mininet/OVS environment: per-host graduated DDoS mitigation with MEASURED QoS.

Actions per host: 0 allow | 1 cap 4 Mbps | 2 cap 1 Mbps | 3 quarantine (drop rule at controller).
Rewards, costs and metrics come from switch counters (offered vs. passed bytes), not from
which action was picked. Ground-truth roles are used ONLY to shape the reward in simulation;
the agent observes telemetry only (8 features per host, no role/label, no port index).
"""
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

LINK_MBPS = 10.0
CAPS_KBPS = {0: 0, 1: 4000, 2: 1000, 3: 0}
SERVER_PORT0 = 5200
SCENARIOS = ["volumetric", "pulsing", "flash_crowd", "flash_attack"]
TOTAL_DEMAND = {"volumetric": 4.0, "pulsing": 4.0, "flash_crowd": 12.0, "flash_attack": 8.0}
OBS_DIM = 8
GAMMA = 0.5
PULSE_SH = "/tmp/pulse.sh"
PULSE_ON, PULSE_OFF = 2, 3


def parse_flows(text):
    """Bytes passed per ingress port toward the server (port 1), from `ovs-ofctl dump-flows`."""
    passed = {}
    for line in text.splitlines():
        if "priority=10," not in line or "n_bytes=" not in line:
            continue
        mb = re.search(r"n_bytes=(\d+)", line)
        mi = re.search(r'in_port="?(?:s1-eth)?(\d+)"?', line)
        mo = re.search(r'output:"?(?:s1-eth)?(\d+)"?', line)
        if not (mb and mi and mo):
            continue
        ip, op = int(mi.group(1)), int(mo.group(1))
        if op != 1 or ip == 1:
            continue
        passed[ip] = passed.get(ip, 0) + int(mb.group(1))
    return passed


def static_act(obs, thr_mbps):
    """Static threshold baseline: quarantine when offered rate exceeds thr_mbps."""
    return 3 if obs[0] * 10.0 > thr_mbps else 0


def _build_topo(n_hosts):
    from mininet.link import TCLink
    from mininet.topo import Topo

    class Star(Topo):
        def build(self):
            s1 = self.addSwitch("s1", protocols="OpenFlow13")
            for i in range(1, n_hosts + 1):
                h = self.addHost(f"h{i}", ip=f"10.0.0.{i}/24")
                self.addLink(h, s1, cls=TCLink, bw=10, delay="1ms", max_queue_size=100)

    return Star()


class SDNEnv(gym.Env):
    metadata = {}

    def __init__(self, algo="cppo", scenario="mixed", n_hosts=5, sweeps=8, binary=False,
                 lam_mode="fixed", cost_limit=0.20, log_csv=None, settle=0.6):
        super().__init__()
        self.algo, self.scenario, self.n_hosts = algo, scenario, n_hosts
        self.sweeps, self.binary, self.lam_mode = sweeps, binary, lam_mode
        self.cost_limit, self.log_csv, self.settle = cost_limit, log_csv, settle
        self.observation_space = spaces.Box(0.0, 1.0, shape=(OBS_DIM,), dtype=np.float32)
        self.action_space = spaces.Discrete(2 if binary else 4)
        self.order = list(range(2, n_hosts + 1))
        self.net = None
        self.eps = 0
        self.lam = 1.0
        self.cur = {h: 0 for h in self.order}
        self.m = {h: dict(off=0.0, pas=0.0, pps=0.0, pkt=0.0, dt=1.0) for h in self.order}
        self.off_prev = {h: 0.0 for h in self.order}
        self.off_at_visit = {h: 0.0 for h in self.order}
        self.util = 0.0
        self.last_metrics = {}
        self._warned = False
        if log_csv:
            with open(log_csv, "w", newline="") as f:
                csv.writer(f).writerow(["episode", "scenario", "reward", "mitigation", "ben_loss",
                                        "false_throttle", "rtt_ms", "ping_loss", "lambda"])

    # ------------------------------------------------------------------ low-level I/O
    def _post(self, path, payload):
        req = urllib.request.Request(f"http://127.0.0.1:8080{path}", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        try:
            urllib.request.urlopen(req, timeout=2).read()
        except Exception as e:  # noqa: BLE001
            if not self._warned:
                print(f"[env] WARNING: REST post failed ({e}); is controller.py running?", flush=True)
                self._warned = True

    def _check_controller(self):
        try:
            urllib.request.urlopen("http://127.0.0.1:8080/stats", timeout=2).read()
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"controller REST API not reachable on :8080 ({e}). Start controller.py first.")

    def _start_net(self):
        from mininet.link import TCLink
        from mininet.log import setLogLevel
        from mininet.net import Mininet
        from mininet.node import OVSSwitch, RemoteController
        setLogLevel("warning")
        self._check_controller()
        os.system("mn -c > /dev/null 2>&1")
        with open(PULSE_SH, "w") as f:
            f.write("#!/bin/bash\nwhile true; do timeout $3 hping3 --udp -p 80 -d $1 -i u$2 10.0.0.1 "
                    "> /dev/null 2>&1; sleep $4; done\n")
        os.chmod(PULSE_SH, 0o755)
        self.net = Mininet(topo=_build_topo(self.n_hosts), switch=OVSSwitch, controller=None, link=TCLink)
        self.net.addController("c0", controller=RemoteController, ip="127.0.0.1", port=6633)
        self.net.start()
        time.sleep(3)
        for i in range(1, self.n_hosts + 1):
            self.net.get(f"h{i}").cmd(f"ethtool -K h{i}-eth0 tso off gso off gro off 2>/dev/null")
            os.system(f"ethtool -K s1-eth{i} tso off gso off gro off > /dev/null 2>&1")
        self.net.pingAll()

    def _kill_traffic(self):
        os.system("pkill -f pulse.sh >/dev/null 2>&1; pkill -f hping3 >/dev/null 2>&1; "
                  "pkill -f 'iperf3 -c' >/dev/null 2>&1")

    def _restart_servers(self):
        os.system("pkill -f 'iperf3 -s' >/dev/null 2>&1")
        time.sleep(0.3)
        h1 = self.net.get("h1")
        for h in self.order:
            h1.cmd(f"iperf3 -s -p {SERVER_PORT0 + h} -D")
        time.sleep(0.4)

    def _start_traffic(self, scen, part="all"):
        for h in (self.benign if part in ("all", "benign") else []):
            self.net.get(f"h{h}").cmd(f"iperf3 -c 10.0.0.1 -p {SERVER_PORT0 + h} -t 3600 "
                                      f"-b {self.demand[h]:.2f}M > /dev/null 2>&1 &")
        for h in (self.attackers if part in ("all", "attack") else []):
            node = self.net.get(f"h{h}")
            if scen == "pulsing":
                node.cmd(f"bash {PULSE_SH} {self.atk_size} {self.atk_int} {PULSE_ON} {PULSE_OFF} "
                         "> /dev/null 2>&1 &")
            else:
                node.cmd(f"hping3 --udp -p 80 -d {self.atk_size} -i u{self.atk_int} 10.0.0.1 "
                         "> /dev/null 2>&1 &")

    def _apply(self, h, act):
        rate = CAPS_KBPS[act]
        burst = max(100, rate // 10) if rate else 0
        subprocess.run(["ovs-vsctl", "set", "interface", f"s1-eth{h}", f"ingress_policing_rate={rate}",
                        f"ingress_policing_burst={burst}"], timeout=5, capture_output=True)
        self._post("/quarantine", {"ip": f"10.0.0.{h}", "block": act == 3})

    def _read_ports(self):
        out = {}
        for i in range(1, self.n_hosts + 1):
            base = f"/sys/class/net/s1-eth{i}/statistics/"
            vals = []
            for k in ("rx_bytes", "rx_packets", "tx_bytes"):
                with open(base + k) as f:
                    vals.append(int(f.read()))
            out[i] = tuple(vals)
        return out

    def _read_flows(self):
        try:
            r = subprocess.run(["ovs-ofctl", "-O", "OpenFlow13", "dump-flows", "s1"], timeout=5,
                               capture_output=True, text=True)
            return parse_flows(r.stdout)
        except Exception:  # noqa: BLE001
            return {}

    def _probe(self):
        out = self.net.get(f"h{self.probe}").cmd("ping -c 2 -i 0.2 -W 1 10.0.0.1")
        l = re.search(r"([\d.]+)% packet loss", out)
        r = re.search(r"= [\d.]+/([\d.]+)/", out)
        return (float(r.group(1)) if r else float("nan")), (float(l.group(1)) if l else 100.0)

    # ------------------------------------------------------------------ measurement
    def _snapshot(self):
        self.t_prev = time.time()
        self.p_prev = self._read_ports()
        self.f_prev = self._read_flows()

    def _measure(self):
        t = time.time()
        ports, flows = self._read_ports(), self._read_flows()
        dt = max(t - self.t_prev, 0.05)
        srv = (ports[1][2] - self.p_prev[1][2]) * 8 / dt / 1e6
        for h in self.order:
            ob = ports[h][0] - self.p_prev[h][0]
            op = ports[h][1] - self.p_prev[h][1]
            pb = flows.get(h, 0) - self.f_prev.get(h, 0)
            if pb < 0:  # flow was re-installed, counter restarted
                pb = flows.get(h, 0)
            off = max(ob, 0) * 8 / dt / 1e6
            pas = min(pb * 8 / dt / 1e6, off)
            self.m[h] = dict(off=off, pas=pas, pps=max(op, 0) / dt, pkt=(ob / op if op > 0 else 0.0), dt=dt)
        self.util = float(min(1.0, max(srv, 0.0) / LINK_MBPS))
        self.p_prev, self.f_prev, self.t_prev = ports, flows, t

    def _obs(self, h):
        m = self.m[h]
        tot = sum(v["off"] for v in self.m.values()) + 1e-6
        v = [m["off"] / 10, m["pas"] / 10, m["pkt"] / 1500, m["pps"] / 1500, self.cur[h] / 3,
             self.util, m["off"] / tot, self.off_prev[h] / 10]
        return np.clip(np.array(v, dtype=np.float32), 0.0, 1.0)

    # ------------------------------------------------------------------ episode logic
    def _setup_roles(self, scen):
        if scen == "flash_crowd":
            atk = []
        else:
            k = max(1, (self.n_hosts - 1) // 2)
            atk = sorted(int(x) for x in self.np_random.choice(self.order, size=k, replace=False))
        self.attackers = set(atk)
        self.benign = [h for h in self.order if h not in self.attackers]
        self.demand = {h: TOTAL_DEMAND[scen] / len(self.benign) for h in self.benign}
        self.probe = self.benign[0]
        k = max(1, len(atk))
        self.atk_size = int(self.np_random.integers(400, 1401))
        self.atk_int = int(float(np.exp(self.np_random.uniform(np.log(500), np.log(4000)))) * k / 2)
        # ATK_SIZE_MODE (env var): unset = original draw (400-1400 B); fixed1464 = every attacker sends 1,464 B payloads
        # (1,506 B frames); mixed = half of the episodes use 1,464 B. Draws no extra random numbers.
        _mode = os.environ.get('ATK_SIZE_MODE', '')
        if _mode == 'fixed1464' or (_mode == 'mixed' and (int(self.atk_int) + 7 * self.n_hosts) % 2 == 0):
            self.atk_size = 1464

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self._check_controller()
        if self.net is None:
            self._start_net()
        self._kill_traffic()
        for h in self.order:
            self._apply(h, 0)
        self.cur = {h: 0 for h in self.order}
        self._restart_servers()
        self.eps += 1
        scen = self.scenario
        if scen == "mixed":
            scen = SCENARIOS[int(self.np_random.integers(len(SCENARIOS)))]
        self.cur_scen = scen
        self._setup_roles(scen)
        self._start_traffic(scen, "benign")
        time.sleep(5.0)
        self._start_traffic(scen, "attack")
        time.sleep(2.0)
        self.k, self.sweep = 0, 0
        self.acc = dict(atk_off=0.0, atk_pas=0.0, ben_pas=0.0, ben_dem=0.0, ben_n=0, ben_thr=0,
                        costs=[], rtt=[], loss=[], util=[], reward=0.0)
        self._snapshot()
        time.sleep(1.0)
        self._measure()
        self.off_at_visit = {h: self.m[h]["off"] for h in self.order}
        self.off_prev = dict(self.off_at_visit)
        return self._obs(self.order[0]), {}

    def step(self, action):
        act = int(action)
        if self.binary:
            act = 3 if act == 1 else 0
        h = self.order[self.k]
        self.cur[h] = act
        self._apply(h, act)
        time.sleep(self.settle)
        self._measure()
        m = self.m[h]
        dt = m["dt"]
        if h in self.attackers:
            if m["off"] < 0.15:
                r = 0.0  # attacker idle (pulse off): neutral
            else:
                r = 2.0 * (1.0 - min(1.0, m["pas"] / m["off"])) - 1.0
            self.acc["atk_off"] += m["off"] * dt
            self.acc["atk_pas"] += m["pas"] * dt
        else:
            g = min(1.0, m["pas"] / self.demand[h])
            cost = 1.0 - g
            r = 0.5 - self.lam * cost
            self.acc["ben_pas"] += min(m["pas"], self.demand[h]) * dt
            self.acc["ben_dem"] += self.demand[h] * dt
            self.acc["costs"].append(cost)
            self.acc["ben_n"] += 1
            self.acc["ben_thr"] += int(act >= 1)
        self.acc["reward"] += r
        self.off_prev[h] = self.off_at_visit[h]
        self.off_at_visit[h] = m["off"]

        self.k += 1
        done = False
        if self.k == len(self.order):
            self.k = 0
            self.sweep += 1
            rtt, loss = self._probe()
            self.acc["rtt"].append(rtt)
            self.acc["loss"].append(loss)
            self.acc["util"].append(self.util)
            if self.sweep >= self.sweeps:
                done = True
                self._finish_episode()
        info = {"metrics": self.last_metrics} if done else {}
        return self._obs(self.order[self.k]), float(r), False, done, info

    def _finish_episode(self):
        a = self.acc
        rtts = [x for x in a["rtt"] if np.isfinite(x)]
        self.last_metrics = dict(
            scenario=self.cur_scen,
            reward=a["reward"],
            mitigation=(1.0 - a["atk_pas"] / a["atk_off"]) if a["atk_off"] > 1e-6 else float("nan"),
            ben_loss=(1.0 - a["ben_pas"] / a["ben_dem"]) if a["ben_dem"] > 0 else float("nan"),
            false_throttle=a["ben_thr"] / max(a["ben_n"], 1),
            rtt_ms=float(np.mean(rtts)) if rtts else float("nan"),
            ping_loss=float(np.mean(a["loss"])) if a["loss"] else float("nan"),
            util=float(np.mean(a["util"])) if a["util"] else float("nan"),
        )
        if self.lam_mode == "adaptive" and a["costs"]:
            self.lam = float(np.clip(self.lam + 1.0 * (np.mean(a["costs"]) - self.cost_limit), 0.2, 4.0))
        self.last_metrics["lambda"] = self.lam
        if self.log_csv:
            mm = self.last_metrics
            with open(self.log_csv, "a", newline="") as f:
                csv.writer(f).writerow([self.eps, mm["scenario"], round(mm["reward"], 3),
                                        round(mm["mitigation"], 4), round(mm["ben_loss"], 4),
                                        round(mm["false_throttle"], 4), round(mm["rtt_ms"], 2),
                                        round(mm["ping_loss"], 2), round(self.lam, 3)])

    def close(self):
        if self.net is not None:
            self._kill_traffic()
            os.system("pkill -f 'iperf3 -s' >/dev/null 2>&1")
            try:
                self.net.stop()
            finally:
                os.system("mn -c > /dev/null 2>&1")
                self.net = None

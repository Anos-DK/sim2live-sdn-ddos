"""Calibrated fluid-model simulator of the live Mininet testbed.

SimEnv subclasses SDNEnv, so observation features, actions, reward, cost and metrics code are IDENTICAL
to the live environment. Only the physical layer (counters, queues, TCP/UDP dynamics) is simulated, on a
VIRTUAL clock (no sleeping), so training is ~1000x faster than live.

Calibrated from live measurements: hping3 rate law (offered = min(10, 0.95e6/interval * (size+42)*8 Mbps)),
packet sizes (UDP size+42 B, TCP 1506 B), 10 Mbps bottleneck, ingress policing, drop-rule quarantine.
RTT / ping loss are NOT modelled (reported NaN): they exist only in live evaluation.
"""
import math

import numpy as np

import sdn_env
from sdn_env import CAPS_KBPS, LINK_MBPS, PULSE_OFF, PULSE_ON, SDNEnv


class VClock:
    """Virtual clock replacing time.time()/time.sleep() inside sdn_env."""

    def __init__(self):
        self.t = 0.0

    def time(self):
        return self.t

    def sleep(self, s):
        self.t += float(s)


CLOCK = VClock()
sdn_env.time = CLOCK  # sdn_env now runs on virtual time in this process

DEFAULT = dict(tau_up=3.0, tau_dn=0.5, eta=0.95, rto_c=0.5, rto_max=8.0, r_floor=0.05,
               tcp_ovh=1.10, sigma_t=0.25, sigma_u=0.08, noise_tau=1.0,
               tcp_pkt=1506.0, sub=0.1, apply_ovh=0.15, read_ovh=0.05, probe_t=0.5)


def maxmin(ceil, cap):
    """Max-min fair allocation of `cap` among flows with individual ceilings."""
    alloc = {i: 0.0 for i in ceil}
    active = [i for i in ceil if ceil[i] > 1e-12]
    while active and cap > 1e-12:
        share = cap / len(active)
        done = [i for i in active if ceil[i] - alloc[i] <= share + 1e-12]
        if not done:
            for i in active:
                alloc[i] += share
            break
        for i in done:
            cap -= ceil[i] - alloc[i]
            alloc[i] = ceil[i]
            active.remove(i)
    return alloc


class SimEnv(SDNEnv):
    def __init__(self, *a, params=None, **k):
        k["settle"] = 0.6
        super().__init__(*a, **k)
        self.P = dict(DEFAULT)
        if params:
            self.P.update(params)
        self.cur_scen = ""
        self.demand = {}
        self.attackers, self.benign = set(), []
        self._clear_state()

    # ---- physical layer -------------------------------------------------------------
    def _clear_state(self):
        self.tcp, self.udp_run = {}, set()
        self.act = {h: 0 for h in range(2, self.n_hosts + 1)}
        self.last_t = CLOCK.t
        self.nz = {h: 0.0 for h in range(2, self.n_hosts + 1)}
        self.nrng = np.random.default_rng(12345 + getattr(self, "eps", 0))  # private RNG: never touches env RNG

    def _start_net(self):
        self.net = object()
        self.rx_b = {i: 0.0 for i in range(1, self.n_hosts + 1)}
        self.rx_p = {i: 0.0 for i in range(1, self.n_hosts + 1)}
        self.flow_b = {i: 0.0 for i in range(1, self.n_hosts + 1)}
        self.srv_b = 0.0
        self._clear_state()

    def _check_controller(self):
        pass

    def _kill_traffic(self):
        self._integrate()
        self.tcp, self.udp_run = {}, set()

    def _restart_servers(self):
        pass

    def _start_traffic(self, scen, part="all"):
        self._integrate()
        self.nrng = np.random.default_rng(12345 + self.eps)
        if part in ("all", "benign"):
            for h in self.benign:
                self.tcp[h] = dict(r=self.P["r_floor"], hold=0.0, out=0.0)
        if part in ("all", "attack"):
            self.udp_run = set(self.attackers)
            self.atk_t0 = CLOCK.t
            self.A = min(LINK_MBPS, 0.95e6 / self.atk_int * (self.atk_size + 42) * 8 / 1e6)
            self.udp_pkt = self.atk_size + 42.0

    def _apply(self, h, act):
        self._integrate()
        self.act[h] = int(act)
        CLOCK.sleep(self.P["apply_ovh"])

    def _probe(self):
        self._integrate()
        CLOCK.sleep(self.P["probe_t"])
        return float("nan"), float("nan")

    def _read_ports(self):
        self._integrate()
        return {i: (int(self.rx_b[i]), int(self.rx_p[i]), int(self.srv_b) if i == 1 else 0)
                for i in range(1, self.n_hosts + 1)}

    def _read_flows(self):
        self._integrate()
        CLOCK.sleep(self.P["read_ovh"])
        return {h: int(self.flow_b[h]) for h in self.order}

    def close(self):
        self.net = None

    # ---- fluid dynamics -------------------------------------------------------------
    def _integrate(self):
        now = CLOCK.t
        while self.last_t < now - 1e-9:
            h = min(self.P["sub"], now - self.last_t)
            self._sub(self.last_t, h)
            self.last_t += h

    def _sub(self, t, h):
        P, C = self.P, LINK_MBPS
        off, passed, pkt = {}, {}, {}
        a_n = math.exp(-h / P["noise_tau"])
        for i in self.order:
            self.nz[i] = self.nz[i] * a_n + math.sqrt(1 - a_n * a_n) * float(self.nrng.standard_normal())
            if i in self.udp_run:
                on = True
                if self.cur_scen == "pulsing":
                    on = ((t - self.atk_t0) % (PULSE_ON + PULSE_OFF)) < PULSE_ON
                su = P["sigma_u"]
                off[i], pkt[i] = (self.A * math.exp(su * self.nz[i] - su * su / 2) if on else 0.0), self.udp_pkt
            elif i in self.tcp:
                st_ = P["sigma_t"]
                off[i], pkt[i] = self.tcp[i]["r"] * math.exp(st_ * self.nz[i] - st_ * st_ / 2), P["tcp_pkt"]
            else:
                off[i], pkt[i] = 0.0, P["tcp_pkt"]
            a = self.act[i]
            if a == 3:
                passed[i] = 0.0
            elif a in (1, 2):
                passed[i] = min(off[i], CAPS_KBPS[a] / 1000.0)
            else:
                passed[i] = off[i]
        total = sum(passed.values())
        pq = (1.0 - C / total) if total > C else 0.0
        # TCP gets what UDP leaves over (max-min fair), at efficiency eta
        U = sum(passed[i] for i in self.udp_run)
        ceil = {}
        for i in self.tcp:
            a = self.act[i]
            c = self.demand[i] * P["tcp_ovh"]
            if a == 3:
                c = 0.0
            elif a in (1, 2):
                c = min(c, CAPS_KBPS[a] / 1000.0)
            ceil[i] = c
        alloc = maxmin(ceil, max(0.0, C * P["eta"] - U))
        for i, st in self.tcp.items():
            tgt = alloc[i]
            if tgt < st["r"]:
                st["r"] += (tgt - st["r"]) * (1 - math.exp(-h / P["tau_dn"]))
            elif st["hold"] > 0:
                st["hold"] -= h
            else:
                st["r"] += (tgt - st["r"]) * (1 - math.exp(-h / P["tau_up"]))
            if tgt < 0.1 * self.demand[i] * P["tcp_ovh"]:
                st["out"] += h
                st["hold"] = min(P["rto_max"], P["rto_c"] * st["out"])
            else:
                st["out"] = 0.0
            st["r"] = max(st["r"], P["r_floor"])
        f = 1e6 / 8.0 * h
        for i in self.order:
            self.rx_b[i] += off[i] * f
            self.rx_p[i] += off[i] * f / pkt[i]
            self.flow_b[i] += passed[i] * f
        self.srv_b += total * (1.0 - pq) * f

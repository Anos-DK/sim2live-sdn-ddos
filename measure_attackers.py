"""Live calibration (~2 min): offered rate / pps / packet size of hping3 attackers and iperf3 TCP flows,
read from switch-port counters exactly as the environment does. Needs controller.py running."""
import csv
import os
import time

from mininet.link import TCLink
from mininet.log import setLogLevel
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController

from sdn_env import _build_topo


def rd(i):
    b = f"/sys/class/net/s1-eth{i}/statistics/"
    with open(b + "rx_bytes") as f1, open(b + "rx_packets") as f2:
        return int(f1.read()), int(f2.read())


setLogLevel("warning")
os.system("mn -c > /dev/null 2>&1; pkill -f hping3; pkill -f iperf3")
net = Mininet(topo=_build_topo(2), switch=OVSSwitch, controller=None, link=TCLink)
net.addController("c0", controller=RemoteController, ip="127.0.0.1", port=6633)
net.start()
time.sleep(3)
for i in (1, 2):
    net.get(f"h{i}").cmd(f"ethtool -K h{i}-eth0 tso off gso off gro off 2>/dev/null")
    os.system(f"ethtool -K s1-eth{i} tso off gso off gro off > /dev/null 2>&1")
net.pingAll()
h1, h2 = net.get("h1"), net.get("h2")
h1.cmd("iperf3 -s -p 5300 -D")
time.sleep(1)
rows = []


def measure(kind, a, b, cmd, T=4.0):
    h2.cmd(cmd + " &")
    time.sleep(1.5)
    b0, p0 = rd(2)
    t0 = time.time()
    time.sleep(T)
    b1, p1 = rd(2)
    dt = time.time() - t0
    os.system("pkill -f hping3 >/dev/null 2>&1; pkill -f 'iperf3 -c' >/dev/null 2>&1")
    time.sleep(1.0)
    mbps, pps = (b1 - b0) * 8 / dt / 1e6, (p1 - p0) / dt
    pkt = (b1 - b0) / max(p1 - p0, 1)
    rows.append([kind, a, b, round(mbps, 3), round(pps, 1), round(pkt, 1)])
    print(f"{kind:5s} size/rate={a:>5} interval={b:>5}  offered={mbps:6.2f} Mbps  pps={pps:7.0f}  pkt={pkt:6.0f} B", flush=True)


try:
    for size in (400, 900, 1400):
        for interval in (500, 1000, 2000, 4000):
            measure("udp", size, interval,
                    f"hping3 --udp -p 80 -d {size} -i u{interval} 10.0.0.1 > /dev/null 2>&1")
    for rate in (1, 2, 3, 4, 6):
        measure("tcp", rate, 0, f"iperf3 -c 10.0.0.1 -p 5300 -t 30 -b {rate}M > /dev/null 2>&1")
finally:
    os.system("pkill -f hping3; pkill -f iperf3")
    net.stop()
    os.system("mn -c > /dev/null 2>&1")
    with open("attacker_calib.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kind", "size_or_rate", "interval_us", "offered_mbps", "pps", "pkt_bytes"])
        w.writerows(rows)

import json, os, re, shutil, time, urllib.request, csv
from mininet.link import TCLink
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.topo import Topo

N = 5
BENIGN = [2, 3]
ATTACK = [4, 5]
PORT0 = 5200


class Star(Topo):
    def build(self):
        s1 = self.addSwitch("s1", protocols="OpenFlow13")
        for i in range(1, N + 1):
            h = self.addHost(f"h{i}", ip=f"10.0.0.{i}/24")
            self.addLink(h, s1, cls=TCLink, bw=10, delay="1ms", max_queue_size=100)


def post(path, payload):
    req = urllib.request.Request(
        f"http://127.0.0.1:8080{path}", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        urllib.request.urlopen(req, timeout=2)
    except Exception as e:
        print("REST error:", e)


def tx_bytes():
    with open("/sys/class/net/s1-eth1/statistics/tx_bytes") as f:
        return int(f.read())


def police(port, kbps):
    burst = max(100, kbps // 10) if kbps else 0
    os.system(f"ovs-vsctl set interface s1-eth{port} "
              f"ingress_policing_rate={kbps} ingress_policing_burst={burst}")


def goodput(i):
    try:
        with open(f"/tmp/ip_{i}.json") as f:
            return json.load(f)["end"]["sum_received"]["bits_per_second"] / 1e6
    except Exception:
        return float("nan")


def run(net, label, bw, atk, caps, quar, T=14):
    for i in range(2, N + 1):
        police(i, caps.get(i, 0))
        post("/quarantine", {"ip": f"10.0.0.{i}", "block": i in quar})
    os.system("pkill -f hping3; pkill -f 'iperf3 -c'")
    time.sleep(1)
    for i in BENIGN:
        net.get(f"h{i}").cmd(f"iperf3 -c 10.0.0.1 -p {PORT0 + i} -t {T} -b {bw[i]}M -J > /tmp/ip_{i}.json 2>&1 &")
    for i in atk:
        net.get(f"h{i}").cmd("hping3 --udp -p 80 -d 1000 -i u1000 10.0.0.1 > /dev/null 2>&1 &")
    time.sleep(4)
    b0, t0 = tx_bytes(), time.time()
    out = net.get("h2").cmd("ping -c 15 -i 0.3 -W 1 10.0.0.1")
    dt = time.time() - t0
    srv = (tx_bytes() - b0) * 8 / dt / 1e6
    os.system("pkill -f hping3")
    time.sleep(max(0, T - 4 - dt) + 3)
    m = re.search(r"= ([\d.]+)/([\d.]+)/([\d.]+)", out)
    l = re.search(r"([\d.]+)% packet loss", out)
    rtt_avg = float(m.group(2)) if m else float("nan")
    rtt_max = float(m.group(3)) if m else float("nan")
    loss = float(l.group(1)) if l else float("nan")
    gp = [goodput(i) for i in BENIGN]
    row = [label, round(srv, 2), round(sum(gp), 2), round(max(0, srv - sum(gp)), 2),
           round(rtt_avg, 1), round(rtt_max, 1), loss]
    print(f"{label:20s} server={row[1]:6.2f}  benign_gp={row[2]:5.2f} (h2={gp[0]:.2f} h3={gp[1]:.2f})  "
          f"atk_est={row[3]:5.2f}  rtt avg/max={row[4]}/{row[5]} ms  loss={loss}%")
    return row


if __name__ == "__main__":
    os.system("mn -c > /dev/null 2>&1; pkill -f iperf3; pkill -f hping3")
    print("hping3:", shutil.which("hping3"), "| ethtool:", shutil.which("ethtool"))
    net = Mininet(topo=Star(), switch=OVSSwitch, controller=None, link=TCLink)
    net.addController("c0", controller=RemoteController, ip="127.0.0.1", port=6633)
    net.start()
    time.sleep(3)
    net.pingAll()
    for i in range(1, N + 1):
        net.get(f"h{i}").cmd(f"ethtool -K h{i}-eth0 tso off gso off gro off 2>/dev/null")
        os.system(f"ethtool -K s1-eth{i} tso off gso off gro off 2>/dev/null")
    for i in BENIGN:
        net.get("h1").cmd(f"iperf3 -s -p {PORT0 + i} -D")
    time.sleep(1)

    base, flash = {2: 2, 3: 2}, {2: 6, 3: 6}
    tests = [
        ("benign_only",       base,  [],     {},                 ()),
        ("attack_no_action",  base,  ATTACK, {},                 ()),
        ("attack_cap4000",    base,  ATTACK, {4: 4000, 5: 4000}, ()),
        ("attack_cap1000",    base,  ATTACK, {4: 1000, 5: 1000}, ()),
        ("attack_quarantine", base,  ATTACK, {},                 (4, 5)),
        ("flash_no_action",   flash, [],     {},                 ()),
        ("flash_cap4000",     flash, [],     {2: 4000, 3: 4000}, ()),
        ("flash_cap1000",     flash, [],     {2: 1000, 3: 1000}, ()),
        ("flash_quarantine",  flash, [],     {},                 (2, 3)),
    ]
    rows = []
    try:
        for t in tests:
            rows.append(run(net, *t))
    finally:
        for i in range(2, N + 1):
            police(i, 0)
            post("/quarantine", {"ip": f"10.0.0.{i}", "block": False})
        os.system("pkill -f iperf3; pkill -f hping3")
        net.stop()
        os.system("mn -c > /dev/null 2>&1")
        with open("calib_results.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["condition", "server_mbps", "benign_gp_mbps", "attack_est_mbps", "rtt_avg_ms", "rtt_max_ms", "loss_pct"])
            w.writerows(rows)

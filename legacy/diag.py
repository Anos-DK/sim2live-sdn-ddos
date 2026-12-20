import time, os
from run_experiments import SDNPerHostEnv

def rx(env):
    out = env.net.get("h1").cmd("cat /proc/net/dev")
    for line in out.splitlines():
        if "h1-eth0" in line:
            f = line.split(":")[1].split()
            return int(f[0]), int(f[1])
    return 0, 0

def rate(env, secs=5):
    b0, p0 = rx(env); time.sleep(secs); b1, p1 = rx(env)
    return (b1 - b0) * 8 / secs / 1e6, (p1 - p0) / secs

env = SDNPerHostEnv(scenario="volumetric", n_hosts=5, sweeps_per_ep=10)
env.reset()
print("running iperf3 clients:", os.popen("pgrep -fc 'iperf3 -c'").read().strip())
print(os.popen("pgrep -a iperf3").read())
for name, act in [("none", 0), ("throttle50", 1), ("throttle80", 2), ("quarantine", 3)]:
    for p in ["4", "5"]:
        env.current_actions[p] = act
        env._apply_action(p, act)
    time.sleep(1)
    mbps, pps = rate(env)
    print(f"{name:11s} server rx: {mbps:6.2f} Mbps  {pps:8.0f} pps")
env.close()

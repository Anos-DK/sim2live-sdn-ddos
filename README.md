# Sim2Live: reinforcement learning for DDoS mitigation in SDN, live testbed and simulator

Code, raw results and analysis scripts for the paper

> **Sim-to-live reinforcement learning for DDoS mitigation in software-defined networks: when do learned policies beat fixed thresholds, and do they exploit a packet-size shortcut?**
> Muzaddid Al Fishani, Tahsin Tasnim Talha. Department of Electronics and Communication Engineering, Hajee Mohammad Danesh Science and Technology University, Dinajpur, Bangladesh.

An agent chooses one of four actions for every host of an emulated SDN (allow, cap at 4 Mbps, cap at 1 Mbps, quarantine). We compare DQN, binary PPO, graduated PPO and a Lagrangian-constrained PPO (C-PPO) with two fixed-threshold baselines (2.5 and 5 Mbps), using benign goodput loss and attack mitigation measured from switch counters on a Mininet / Open vSwitch testbed. Policies are trained in a fluid-model simulator calibrated to the testbed and evaluated frozen on the live testbed. A stress test shows that the full-telemetry policies exploited the frame size of the attack traffic (a packet-size shortcut).

**Everything in the paper can be rebuilt from the data in this repository without the testbed** (see *Quick start*). The testbed experiments themselves need Linux, root rights and a few hours per run.

## Repository layout

| Path | Content |
|---|---|
| `controller.py` | OS-Ken OpenFlow 1.3 controller with a small REST API (port 8080): L2 forwarding, ingress policing, drop rules, port counters |
| `sdn_env.py` | Live Mininet/OVS Gymnasium environment: 8 telemetry features per host, 4 actions, reward and cost from switch counters |
| `sim_env.py`, `sim_params.json` | Calibrated fluid-model simulator (subclass of the live environment, virtual clock) and its fitted parameters |
| `sim_fit.py` | Fits and validates the simulator against live results |
| `sim_train.py` | Trains DQN, binary PPO, graduated PPO, C-PPO in the simulator (60,000 steps, seeds 0 to 4) and evaluates them in simulation |
| `run_all.py` | Live training (1,500 steps) and live evaluation of the learners and the static baselines (resumable) |
| `live_eval.py` | Live evaluation of frozen sim-trained policies |
| `live_static_extra.py` | Live runs of the two static baselines on extra seeds |
| `calibrate.py`, `measure_attackers.py`, `sanity.py` | Live calibration measurements and scripted-policy sanity check |
| `analyze_all.py` | Tables and figures for the main results (writes `paper_out/`) |
| `analyze_stress.py` | Tables 8, 9 and 10: frame-size stress tests (writes `paper_out/`) |
| `stress_test.py` | Frame-size stress test in simulation (no testbed, no PyTorch needed) |
| `plot_results.py` | Quick plots for a `results/`-style folder |
| `figures/` | Fig. 1 (PDF and PNG) and the images of Figs. 2 to 5 as used in the manuscript |
| `legacy/` | Early prototypes (`run_experiments.py`, `train_cppo.py`, `diag.py`), superseded by the scripts above |
| `logs/` | Console logs of the main runs and the output of `analyze_all.py` |
| `paper_out/` | Generated tables (`.csv`, `.md`) and figures |

Result folders (one `eval_all.csv` per live run, `sim_eval.csv` for simulation; column definitions in [DATA.md](DATA.md)):

| Folder | What it holds | Paper |
|---|---|---|
| `results/` | Live: static baselines (seeds 0 to 4) and live-trained learners (seeds 0 to 2, 1,500 steps), with the trained models | Fig. 2, Tables 4 to 6 (baselines) |
| `sim_results/` | Simulator: models, training curves and simulated evaluation of the full-telemetry learners (seeds 0 to 4) | Fig. 3 |
| `sim_results_rateonly/` | Same with packet-size and packet-rate features masked (`--mask pkt`) | Figs. 3 and 5 |
| `live_full/` | Live evaluation of the frozen sim-trained policies, full telemetry (seeds 0 to 4) | Figs. 2 to 4, Tables 4 to 7 |
| `live_rateonly/` | Live evaluation of the frozen rate-only policies (seeds 0 to 4) | Fig. 5, Tables 4 to 7 |
| `live_atk1464/`, `static_atk1464/` | Live stress test: every attacker sends 1,464 B payloads (`ATK_SIZE_MODE=fixed1464`), learners and thresholds | Table 9 |
| `sim_results_mixed/`, `live_mixed_1464/` | Policies retrained with mixed attack frame sizes (`ATK_SIZE_MODE=mixed`) and their live evaluation against 1,464 B attackers | Table 10 |
| `stress_sim/` | Simulator stress test output (`stress_results.csv`, produced by `stress_test.py`) | Table 8 |

## Quick start: rebuild the tables and figures from the included data

No testbed is needed. Python 3.10 or newer:

```bash
git clone https://github.com/Anos-DK/sim2live-sdn-ddos.git
cd sim2live-sdn-ddos
python3 -m venv .venv && source .venv/bin/activate
pip install numpy pandas matplotlib gymnasium
python analyze_all.py        # main tables and figures  -> paper_out/ (and the paired-difference listing on screen)
python stress_test.py        # simulator stress test    -> stress_sim/stress_results.csv (about 1 minute)
python analyze_stress.py     # Tables 8, 9, 10          -> paper_out/
```

`analyze_stress.py` prints the numbers quoted in Section 5.5 of the paper (paired differences from the 5 Mbps threshold in every condition). Intervals are 95% t-intervals over seeds (t = 2.776 for 5 seeds); comparisons are paired by seed.

## Running the testbed experiments

### Environment

The paper used Debian GNU/Linux 13, Python 3.13.5, Mininet 2.3.0, Open vSwitch 3.5.0 (OpenFlow 1.3), OS-Ken 5.0.0, iperf3 3.18, hping3, PyTorch (CPU) 2.15.0, Stable-Baselines3 2.9.2, Gymnasium 1.4.0 on 4 CPU cores without GPU. The scripts need root (Mininet).

```bash
sudo apt install mininet openvswitch-switch iperf3 hping3 python3-venv
sudo service openvswitch-switch start
python3 -m venv --system-site-packages venv        # lets the venv see the apt-installed Mininet
./venv/bin/pip install -r requirements.txt
```

If a run is interrupted, clean up before starting again:

```bash
sudo pkill -f controller.py; sudo pkill -f hping3; sudo pkill -f iperf3; sudo mn -c
```

### Pipeline

Run the controller in one terminal and keep it open; run everything else from a second terminal. All runs are resumable (finished runs are skipped).

```bash
# terminal 1
sudo ./venv/bin/python controller.py            # wait for "REST API ready on port 8080"

# terminal 2
# 1. optional live measurements used to build the simulator
sudo ./venv/bin/python measure_attackers.py
sudo ./venv/bin/python sanity.py
# 2. live training (1,500 steps) and live evaluation of learners and static baselines, seeds 0 to 2
sudo nice -n 10 ./venv/bin/python run_all.py --seeds 0 1 2                # -> results/
sudo nice -n 10 ./venv/bin/python live_static_extra.py --seeds 3 4        # static baselines, seeds 3 and 4
# 3. fit and check the simulator against the live results
./venv/bin/python sim_fit.py            # add "--fit 200" to re-fit; parameters are stored in sim_params.json
# 4. train in the simulator (about half an hour on 4 cores for both sets)
./venv/bin/python sim_train.py --out sim_results
./venv/bin/python sim_train.py --out sim_results_rateonly --mask pkt
# 5. live evaluation of the frozen sim-trained policies (about 2.7 hours per set of 5 seeds)
sudo nice -n 10 ./venv/bin/python live_eval.py --src sim_results --out live_full --seeds 0 1 2 3 4
sudo nice -n 10 ./venv/bin/python live_eval.py --src sim_results_rateonly --mask pkt --out live_rateonly --seeds 0 1 2 3 4
# 6. packet-size stress test (live)
sudo env ATK_SIZE_MODE=fixed1464 nice -n 10 ./venv/bin/python live_eval.py --src sim_results --out live_atk1464 --seeds 0 1 2 3 4
sudo env ATK_SIZE_MODE=fixed1464 ./venv/bin/python -c "import live_static_extra as s; s.main(['--seeds','0','1','2','3','4'], outdir='static_atk1464')"
# 7. retrain with mixed attack frame sizes (simulator), then evaluate live against 1,464 B attackers
ATK_SIZE_MODE=mixed ./venv/bin/python sim_train.py --out sim_results_mixed
sudo env ATK_SIZE_MODE=fixed1464 nice -n 10 ./venv/bin/python live_eval.py --src sim_results_mixed --out live_mixed_1464 --seeds 0 1 2 3 4
```

`ATK_SIZE_MODE` is read in `sdn_env.py`: unset keeps the original attack payload draw (400 to 1,400 B) and reproduces the original results exactly; `fixed1464` makes every attacker send 1,464 B payloads (1,506 B frames, the size of the benign TCP frames); `mixed` does so in half of the episodes. The setting draws no extra random numbers, so attacker sets, rates and all later draws are identical across modes. The sending interval is not changed, so with `fixed1464` the offered attack rate is higher (about 1.6 times on average).

## Notes on interpretation

* **Simulation results are simulation results.** Tables and figures that use `sim_results*` or `stress_sim/` are labelled as such in the paper; round-trip time and ping loss exist only in live evaluation.
* **Metrics come from switch counters** (post-policing byte counters), not from receiver-side iperf3 logs. This is listed as a limitation in the paper.
* The static baselines on seeds 0 to 2 were also used to calibrate the simulator (disclosed in the paper); `analyze_stress.py` and `analyze_all.py` report paired differences over seeds 0 to 4.
* With five seeds and two episodes per seed and condition, intervals are wide. Intervals are not corrected for multiplicity.

## License

Code and data are released under the MIT License (see `LICENSE`).

## Confirmatory Run (10 Fresh Seeds, Rate-Matched)
To reproduce the 10-seed confirmatory evaluation in Section 5.6 (Tables 9–10 and Fig. 6):
1. Prepare configurations and reference detectors: `python3 final_prep.py`
2. Run live confirmatory evaluation: `sudo python3 final_run.py`
3. Generate summary tables: `python3 final_analyze.py`

## Confirmatory Run (10 Fresh Seeds, Rate-Matched)
To reproduce the 10-seed confirmatory evaluation in Section 5.6 (Tables 9–10 and Fig. 6):
1. Prepare configurations and reference detectors: `python3 final_prep.py`
2. Run live confirmatory evaluation: `sudo python3 final_run.py`
3. Generate summary tables: `python3 final_analyze.py`

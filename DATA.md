# Data dictionary

## Live evaluation files (`eval_all.csv`)

One row per evaluation episode (about 40 s, 10 control sweeps). Folders: `results/`, `live_full/`, `live_rateonly/`, `live_atk1464/`, `static_atk1464/`, `live_mixed_1464/`.

| Column | Meaning |
|---|---|
| `algo` | `static_lo` (2.5 Mbps threshold), `static_hi` (5 Mbps threshold); live-trained learners `dqn`, `ppo_binary`, `ppo_grad`, `cppo`; frozen sim-trained learners carry the prefix `sim_` (`sim_dqn`, ...) |
| `seed` | Seed 0 to 4. The seed fixes the episode configurations (attacker set, attack rate and payload size), so methods are paired by seed |
| `scenario` | `volumetric`, `pulsing`, `flash_crowd`, `flash_attack` |
| `n_hosts` | 5 or 9 (4 or 8 clients plus the server) |
| `ep` | Episode index within seed and condition (2 per seed in live runs, 10 in simulation) |
| `mitigation` | Share of attack traffic blocked (post-policing counters). `NaN` when there is no attack (flash crowd) |
| `ben_loss` | Benign goodput loss: 1 minus passed over offered benign bytes at the switch (lower is better). Switch counters, not receiver-side measurements |
| `false_throttle` | Share of benign hosts throttled (any action other than allow) |
| `rtt_ms`, `ping_loss` | Live round-trip time and ping loss of a probe host (not modelled in the simulator) |
| `util` | Bottleneck utilisation |
| `infer_ms` | Policy inference time per decision (ms) |
| `reward` | Episode reward |

## Simulator files (`sim_results*/sim_eval.csv`, `stress_sim/stress_results.csv`)

Same columns without live-only measurements (`rtt_ms`, `ping_loss` are `NaN`). `stress_results.csv` additionally has `tele` (`full`, `rate`, `-` for static), `variant` (`original`, `atk1506`, `benign600`).

## Models and training logs

`sim_results*/model_<algo>_s<seed>.zip` are Stable-Baselines3 model files (frozen sim-trained policies); `train_<algo>_s<seed>.csv` are the training curves. `results/` holds the live-trained models.

## Generated tables (`paper_out/`)

| File | Content | Paper |
|---|---|---|
| `table1_live_full_telemetry.*` | Live benign loss and mitigation per method and condition, full telemetry | Tables 4 and 5 |
| `table2_live_rate_only.*` | Same, rate-only telemetry | Tables 4 and 5 |
| `table3_paired_differences.*` | Paired differences between methods and variants | Tables 6 and 7 |
| `table4_sim_vs_live.*` | Simulated versus live results per policy and condition (simulator fidelity) | Fig. 3 |
| `fig1_*` to `fig4_*.png` | Plots produced by `analyze_all.py` | similar to Figs. 2 to 5 |
| `table8_sim_stress.csv`, `table9_live_atk1464.csv`, `table10_live_mixed.csv` | Frame-size stress tests | Tables 8 to 10 |

Interval convention: mean ± half-width of the 95% t-interval over seeds (t = 2.776 for 5 seeds, 4.303 for 3 seeds).

## Confirmatory Run Outputs (`final_run/` and `final_out/`)
- `final_cfg.json` & `clf.npz`: Confirmatory episode configurations (seeds 100–109) and pre-trained supervised detector weights.
- `final_run/episodes.csv` & `final_run/trace.csv`: Per-episode metrics (including iperf3 receiver-side goodput) and per-decision action traces.
- `final_out/tableA_means.csv` & `final_out/tableB_paired.csv`: Aggregated means and paired differences corresponding to Tables 9 and 10 in the manuscript.
- `final_out/tableC_frame_size_effect.csv` & `final_out/tableD_time_to_quarantine.csv`: Frame-size sensitivity and time-to-first-quarantine statistics reported in Section 5.6.

## Confirmatory Run Outputs (`final_run/` and `final_out/`)
- `final_cfg.json` & `clf.npz`: Confirmatory episode configurations (seeds 100–109) and pre-trained supervised detector weights.
- `final_run/episodes.csv` & `final_run/trace.csv`: Per-episode metrics (including iperf3 receiver-side goodput) and per-decision action traces.
- `final_out/tableA_means.csv` & `final_out/tableB_paired.csv`: Aggregated means and paired differences corresponding to Tables 9 and 10 in the manuscript.
- `final_out/tableC_frame_size_effect.csv` & `final_out/tableD_time_to_quarantine.csv`: Frame-size sensitivity and time-to-first-quarantine statistics reported in Section 5.6.

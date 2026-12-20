| condition             | method                                                   | mitigation        | ben_loss          | false_throttle    | ping_loss           | rtt_ms             |
|:----------------------|:---------------------------------------------------------|:------------------|:------------------|:------------------|:--------------------|:-------------------|
| Volumetric            | Static 5 Mbps                                            | 0.41 ± 0.46 (n=5) | 0.33 ± 0.20 (n=5) | 0.14 ± 0.19 (n=5) | 19.50 ± 25.06 (n=5) | 49.6 ± 26.7 (n=5)  |
| Volumetric            | sim-trained DQN (graduated)                              | 1.00 ± 0.01 (n=5) | 0.38 ± 0.13 (n=5) | 0.70 ± 0.39 (n=5) | 21.00 ± 32.96 (n=5) | 18.4 ± 9.8 (n=5)   |
| Volumetric            | sim-trained PPO (binary)                                 | 0.98 ± 0.06 (n=5) | 0.42 ± 0.25 (n=5) | 0.34 ± 0.29 (n=5) | 30.00 ± 55.52 (n=5) | 24.7 ± 8.2 (n=4)   |
| Volumetric            | sim-trained PPO (graduated)                              | 0.88 ± 0.27 (n=5) | 0.32 ± 0.22 (n=5) | 0.57 ± 0.44 (n=5) | 20.00 ± 34.00 (n=5) | 21.8 ± 10.8 (n=5)  |
| Volumetric            | sim-trained C-PPO (graduated, adaptive lambda)           | 0.75 ± 0.54 (n=5) | 0.36 ± 0.30 (n=5) | 0.80 ± 0.39 (n=5) | 28.00 ± 50.73 (n=5) | 36.1 ± 52.1 (n=5)  |
| Volumetric            | sim-trained rate-only DQN (graduated)                    | 0.85 ± 0.26 (n=5) | 0.42 ± 0.25 (n=5) | 0.76 ± 0.19 (n=5) | 28.00 ± 29.96 (n=5) | 22.8 ± 15.0 (n=5)  |
| Volumetric            | sim-trained rate-only PPO (binary)                       | 0.53 ± 0.35 (n=5) | 0.63 ± 0.46 (n=5) | 0.45 ± 0.41 (n=5) | 43.00 ± 55.45 (n=5) | 66.4 ± 45.2 (n=4)  |
| Volumetric            | sim-trained rate-only PPO (graduated)                    | 0.44 ± 0.46 (n=5) | 0.22 ± 0.13 (n=5) | 0.94 ± 0.17 (n=5) | 19.50 ± 31.83 (n=5) | 45.7 ± 19.6 (n=5)  |
| Volumetric            | sim-trained rate-only C-PPO (graduated, adaptive lambda) | 0.37 ± 0.32 (n=5) | 0.30 ± 0.22 (n=5) | 0.86 ± 0.39 (n=5) | 13.00 ± 19.80 (n=5) | 61.9 ± 25.1 (n=5)  |
| Pulsing               | Static 5 Mbps                                            | 0.16 ± 0.14 (n=5) | 0.24 ± 0.20 (n=5) | 0.05 ± 0.09 (n=5) | 11.50 ± 16.80 (n=5) | 42.1 ± 15.1 (n=5)  |
| Pulsing               | sim-trained DQN (graduated)                              | 0.90 ± 0.06 (n=5) | 0.10 ± 0.03 (n=5) | 0.39 ± 0.56 (n=5) | 2.00 ± 2.60 (n=5)   | 26.4 ± 7.9 (n=5)   |
| Pulsing               | sim-trained PPO (binary)                                 | 0.95 ± 0.10 (n=5) | 0.22 ± 0.20 (n=5) | 0.10 ± 0.16 (n=5) | 11.00 ± 27.11 (n=5) | 29.5 ± 4.1 (n=5)   |
| Pulsing               | sim-trained PPO (graduated)                              | 0.93 ± 0.13 (n=5) | 0.10 ± 0.03 (n=5) | 0.40 ± 0.67 (n=5) | 1.00 ± 1.70 (n=5)   | 26.2 ± 10.3 (n=5)  |
| Pulsing               | sim-trained C-PPO (graduated, adaptive lambda)           | 0.90 ± 0.17 (n=5) | 0.08 ± 0.01 (n=5) | 0.67 ± 0.54 (n=5) | 1.00 ± 2.78 (n=5)   | 20.9 ± 5.0 (n=5)   |
| Pulsing               | sim-trained rate-only DQN (graduated)                    | 0.82 ± 0.09 (n=5) | 0.24 ± 0.17 (n=5) | 0.61 ± 0.25 (n=5) | 9.00 ± 13.63 (n=5)  | 24.5 ± 2.8 (n=5)   |
| Pulsing               | sim-trained rate-only PPO (binary)                       | 0.39 ± 0.47 (n=5) | 0.41 ± 0.46 (n=5) | 0.30 ± 0.51 (n=5) | 29.50 ± 51.16 (n=5) | 32.4 ± 3.2 (n=4)   |
| Pulsing               | sim-trained rate-only PPO (graduated)                    | 0.35 ± 0.33 (n=5) | 0.14 ± 0.05 (n=5) | 0.79 ± 0.36 (n=5) | 3.00 ± 6.73 (n=5)   | 38.3 ± 17.3 (n=5)  |
| Pulsing               | sim-trained rate-only C-PPO (graduated, adaptive lambda) | 0.42 ± 0.40 (n=5) | 0.21 ± 0.21 (n=5) | 0.81 ± 0.38 (n=5) | 6.00 ± 10.43 (n=5)  | 27.6 ± 15.1 (n=5)  |
| Flash crowd           | Static 5 Mbps                                            | n/a               | 0.19 ± 0.01 (n=5) | 0.00 ± 0.00 (n=5) | 1.00 ± 1.70 (n=5)   | 114.0 ± 1.8 (n=5)  |
| Flash crowd           | sim-trained DQN (graduated)                              | n/a               | 0.21 ± 0.01 (n=5) | 0.39 ± 0.59 (n=5) | 1.50 ± 1.70 (n=5)   | 114.1 ± 1.9 (n=5)  |
| Flash crowd           | sim-trained PPO (binary)                                 | n/a               | 0.19 ± 0.02 (n=5) | 0.00 ± 0.00 (n=5) | 3.50 ± 5.19 (n=5)   | 114.1 ± 2.9 (n=5)  |
| Flash crowd           | sim-trained PPO (graduated)                              | n/a               | 0.20 ± 0.01 (n=5) | 0.40 ± 0.68 (n=5) | 2.00 ± 2.60 (n=5)   | 114.7 ± 2.1 (n=5)  |
| Flash crowd           | sim-trained C-PPO (graduated, adaptive lambda)           | n/a               | 0.23 ± 0.10 (n=5) | 0.67 ± 0.58 (n=5) | 8.50 ± 21.90 (n=5)  | 114.5 ± 1.9 (n=5)  |
| Flash crowd           | sim-trained rate-only DQN (graduated)                    | n/a               | 0.31 ± 0.14 (n=5) | 0.61 ± 0.30 (n=5) | 15.00 ± 17.14 (n=5) | 104.1 ± 10.7 (n=5) |
| Flash crowd           | sim-trained rate-only PPO (binary)                       | n/a               | 0.44 ± 0.46 (n=5) | 0.31 ± 0.56 (n=5) | 28.50 ± 53.92 (n=5) | 111.9 ± 9.1 (n=4)  |
| Flash crowd           | sim-trained rate-only PPO (graduated)                    | n/a               | 0.20 ± 0.02 (n=5) | 0.90 ± 0.17 (n=5) | 2.00 ± 2.60 (n=5)   | 114.2 ± 1.2 (n=5)  |
| Flash crowd           | sim-trained rate-only C-PPO (graduated, adaptive lambda) | n/a               | 0.24 ± 0.13 (n=5) | 0.80 ± 0.56 (n=5) | 5.50 ± 10.15 (n=5)  | 108.5 ± 15.4 (n=5) |
| Flash+attack          | Static 5 Mbps                                            | 0.42 ± 0.46 (n=5) | 0.57 ± 0.18 (n=5) | 0.17 ± 0.26 (n=5) | 22.50 ± 38.39 (n=5) | 61.2 ± 22.2 (n=5)  |
| Flash+attack          | sim-trained DQN (graduated)                              | 1.00 ± 0.01 (n=5) | 0.31 ± 0.10 (n=5) | 0.78 ± 0.26 (n=5) | 20.00 ± 34.00 (n=5) | 31.3 ± 47.4 (n=5)  |
| Flash+attack          | sim-trained PPO (binary)                                 | 0.98 ± 0.06 (n=5) | 0.29 ± 0.19 (n=5) | 0.25 ± 0.22 (n=5) | 20.00 ± 34.00 (n=5) | 81.8 ± 22.6 (n=5)  |
| Flash+attack          | sim-trained PPO (graduated)                              | 0.88 ± 0.27 (n=5) | 0.36 ± 0.18 (n=5) | 0.64 ± 0.42 (n=5) | 20.00 ± 34.00 (n=5) | 55.2 ± 55.5 (n=5)  |
| Flash+attack          | sim-trained C-PPO (graduated, adaptive lambda)           | 0.80 ± 0.56 (n=5) | 0.32 ± 0.32 (n=5) | 0.81 ± 0.34 (n=5) | 28.00 ± 50.73 (n=5) | 53.5 ± 111.0 (n=5) |
| Flash+attack          | sim-trained rate-only DQN (graduated)                    | 0.87 ± 0.27 (n=5) | 0.33 ± 0.23 (n=5) | 0.88 ± 0.18 (n=5) | 19.00 ± 25.37 (n=5) | 27.9 ± 34.5 (n=5)  |
| Flash+attack          | sim-trained rate-only PPO (binary)                       | 0.52 ± 0.36 (n=5) | 0.82 ± 0.22 (n=5) | 0.53 ± 0.33 (n=5) | 60.00 ± 35.93 (n=5) | 82.0 ± 25.8 (n=4)  |
| Flash+attack          | sim-trained rate-only PPO (graduated)                    | 0.44 ± 0.46 (n=5) | 0.37 ± 0.12 (n=5) | 0.92 ± 0.24 (n=5) | 20.50 ± 30.76 (n=5) | 58.1 ± 37.4 (n=5)  |
| Flash+attack          | sim-trained rate-only C-PPO (graduated, adaptive lambda) | 0.37 ± 0.33 (n=5) | 0.57 ± 0.16 (n=5) | 0.89 ± 0.32 (n=5) | 13.50 ± 16.07 (n=5) | 66.4 ± 14.2 (n=5)  |
| Flash+attack, 9 hosts | Static 5 Mbps                                            | 0.47 ± 0.57 (n=5) | 0.40 ± 0.23 (n=5) | 0.10 ± 0.13 (n=5) | 20.00 ± 32.63 (n=5) | 81.4 ± 12.2 (n=5)  |
| Flash+attack, 9 hosts | sim-trained DQN (graduated)                              | 1.00 ± 0.00 (n=5) | 0.47 ± 0.20 (n=5) | 0.72 ± 0.33 (n=5) | 50.00 ± 43.89 (n=5) | 62.4 ± 13.3 (n=4)  |
| Flash+attack, 9 hosts | sim-trained PPO (binary)                                 | 1.00 ± 0.00 (n=5) | 0.42 ± 0.18 (n=5) | 0.35 ± 0.18 (n=5) | 50.50 ± 42.80 (n=5) | 77.7 ± 26.3 (n=4)  |
| Flash+attack, 9 hosts | sim-trained PPO (graduated)                              | 1.00 ± 0.00 (n=5) | 0.45 ± 0.28 (n=5) | 0.54 ± 0.46 (n=5) | 57.00 ± 48.00 (n=5) | 59.9 ± 30.8 (n=4)  |
| Flash+attack, 9 hosts | sim-trained C-PPO (graduated, adaptive lambda)           | 1.00 ± 0.00 (n=5) | 0.45 ± 0.22 (n=5) | 0.72 ± 0.48 (n=5) | 50.50 ± 43.91 (n=5) | 74.9 ± 27.3 (n=4)  |
| Flash+attack, 9 hosts | sim-trained rate-only DQN (graduated)                    | 0.63 ± 0.45 (n=5) | 0.39 ± 0.09 (n=5) | 0.64 ± 0.25 (n=5) | 12.00 ± 10.62 (n=5) | 76.7 ± 7.4 (n=5)   |
| Flash+attack, 9 hosts | sim-trained rate-only PPO (binary)                       | 0.57 ± 0.65 (n=5) | 0.51 ± 0.40 (n=5) | 0.33 ± 0.54 (n=5) | 33.00 ± 52.60 (n=5) | 70.0 ± 39.2 (n=4)  |
| Flash+attack, 9 hosts | sim-trained rate-only PPO (graduated)                    | 0.46 ± 0.57 (n=5) | 0.52 ± 0.33 (n=5) | 0.96 ± 0.12 (n=5) | 37.50 ± 50.62 (n=5) | 77.5 ± 11.1 (n=4)  |
| Flash+attack, 9 hosts | sim-trained rate-only C-PPO (graduated, adaptive lambda) | 0.41 ± 0.50 (n=5) | 0.50 ± 0.25 (n=5) | 0.80 ± 0.55 (n=5) | 20.00 ± 24.63 (n=5) | 74.1 ± 12.3 (n=5)  |
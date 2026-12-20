| condition             | method                                          | mitigation        | ben_loss          | false_throttle    | ping_loss            | rtt_ms             |
|:----------------------|:------------------------------------------------|:------------------|:------------------|:------------------|:---------------------|:-------------------|
| Volumetric            | Static 2.5 Mbps                                 | 0.97 ± 0.07 (n=5) | 0.73 ± 0.10 (n=5) | 0.52 ± 0.09 (n=5) | 51.00 ± 27.55 (n=5)  | 39.8 ± 19.3 (n=5)  |
| Volumetric            | Static 5 Mbps                                   | 0.41 ± 0.46 (n=5) | 0.33 ± 0.20 (n=5) | 0.14 ± 0.19 (n=5) | 19.50 ± 25.06 (n=5)  | 49.6 ± 26.7 (n=5)  |
| Volumetric            | live-trained DQN (graduated)                    | 0.45 ± 0.18 (n=3) | 0.42 ± 0.78 (n=3) | 0.74 ± 1.06 (n=3) | 0.00 ± 0.00 (n=3)    | 20.6 ± 47.5 (n=3)  |
| Volumetric            | live-trained PPO (binary)                       | 1.00 ± 0.00 (n=3) | 0.77 ± 1.00 (n=3) | 0.73 ± 1.15 (n=3) | 66.67 ± 143.43 (n=3) | 23.0 (n=1)         |
| Volumetric            | live-trained PPO (graduated)                    | 0.49 ± 0.83 (n=3) | 0.48 ± 0.54 (n=3) | 1.00 ± 0.00 (n=3) | 1.67 ± 7.17 (n=3)    | 22.2 ± 77.1 (n=3)  |
| Volumetric            | live-trained C-PPO (graduated, adaptive lambda) | 0.46 ± 0.66 (n=3) | 0.39 ± 0.60 (n=3) | 1.00 ± 0.00 (n=3) | 4.17 ± 17.93 (n=3)   | 22.7 ± 71.3 (n=3)  |
| Volumetric            | sim-trained DQN (graduated)                     | 1.00 ± 0.01 (n=5) | 0.38 ± 0.13 (n=5) | 0.70 ± 0.39 (n=5) | 21.00 ± 32.96 (n=5)  | 18.4 ± 9.8 (n=5)   |
| Volumetric            | sim-trained PPO (binary)                        | 0.98 ± 0.06 (n=5) | 0.42 ± 0.25 (n=5) | 0.34 ± 0.29 (n=5) | 30.00 ± 55.52 (n=5)  | 24.7 ± 8.2 (n=4)   |
| Volumetric            | sim-trained PPO (graduated)                     | 0.88 ± 0.27 (n=5) | 0.32 ± 0.22 (n=5) | 0.57 ± 0.44 (n=5) | 20.00 ± 34.00 (n=5)  | 21.8 ± 10.8 (n=5)  |
| Volumetric            | sim-trained C-PPO (graduated, adaptive lambda)  | 0.75 ± 0.54 (n=5) | 0.36 ± 0.30 (n=5) | 0.80 ± 0.39 (n=5) | 28.00 ± 50.73 (n=5)  | 36.1 ± 52.1 (n=5)  |
| Pulsing               | Static 2.5 Mbps                                 | 0.49 ± 0.23 (n=5) | 0.65 ± 0.13 (n=5) | 0.30 ± 0.07 (n=5) | 38.00 ± 13.42 (n=5)  | 45.5 ± 22.6 (n=5)  |
| Pulsing               | Static 5 Mbps                                   | 0.16 ± 0.14 (n=5) | 0.24 ± 0.20 (n=5) | 0.05 ± 0.09 (n=5) | 11.50 ± 16.80 (n=5)  | 42.1 ± 15.1 (n=5)  |
| Pulsing               | live-trained DQN (graduated)                    | 0.48 ± 0.41 (n=3) | 0.50 ± 0.83 (n=3) | 0.70 ± 1.29 (n=3) | 0.00 ± 0.00 (n=3)    | 16.6 ± 36.1 (n=3)  |
| Pulsing               | live-trained PPO (binary)                       | 0.93 ± 0.30 (n=3) | 0.71 ± 1.26 (n=3) | 0.67 ± 1.43 (n=3) | 66.67 ± 143.43 (n=3) | 30.3 (n=1)         |
| Pulsing               | live-trained PPO (graduated)                    | 0.36 ± 0.80 (n=3) | 0.50 ± 0.90 (n=3) | 1.00 ± 0.00 (n=3) | 0.00 ± 0.00 (n=3)    | 14.0 ± 42.0 (n=3)  |
| Pulsing               | live-trained C-PPO (graduated, adaptive lambda) | 0.34 ± 0.68 (n=3) | 0.39 ± 0.73 (n=3) | 1.00 ± 0.00 (n=3) | 0.00 ± 0.00 (n=3)    | 15.2 ± 43.6 (n=3)  |
| Pulsing               | sim-trained DQN (graduated)                     | 0.90 ± 0.06 (n=5) | 0.10 ± 0.03 (n=5) | 0.39 ± 0.56 (n=5) | 2.00 ± 2.60 (n=5)    | 26.4 ± 7.9 (n=5)   |
| Pulsing               | sim-trained PPO (binary)                        | 0.95 ± 0.10 (n=5) | 0.22 ± 0.20 (n=5) | 0.10 ± 0.16 (n=5) | 11.00 ± 27.11 (n=5)  | 29.5 ± 4.1 (n=5)   |
| Pulsing               | sim-trained PPO (graduated)                     | 0.93 ± 0.13 (n=5) | 0.10 ± 0.03 (n=5) | 0.40 ± 0.67 (n=5) | 1.00 ± 1.70 (n=5)    | 26.2 ± 10.3 (n=5)  |
| Pulsing               | sim-trained C-PPO (graduated, adaptive lambda)  | 0.90 ± 0.17 (n=5) | 0.08 ± 0.01 (n=5) | 0.67 ± 0.54 (n=5) | 1.00 ± 2.78 (n=5)    | 20.9 ± 5.0 (n=5)   |
| Flash crowd           | Static 2.5 Mbps                                 | n/a               | 0.97 ± 0.01 (n=5) | 0.50 ± 0.00 (n=5) | 50.00 ± 0.00 (n=5)   | 89.8 ± 20.0 (n=5)  |
| Flash crowd           | Static 5 Mbps                                   | n/a               | 0.19 ± 0.01 (n=5) | 0.00 ± 0.00 (n=5) | 1.00 ± 1.70 (n=5)    | 114.0 ± 1.8 (n=5)  |
| Flash crowd           | live-trained DQN (graduated)                    | n/a               | 0.59 ± 0.83 (n=3) | 0.72 ± 1.20 (n=3) | 0.00 ± 0.00 (n=3)    | 40.6 ± 156.5 (n=3) |
| Flash crowd           | live-trained PPO (binary)                       | n/a               | 0.92 ± 0.32 (n=3) | 0.84 ± 0.70 (n=3) | 83.33 ± 71.72 (n=3)  | 87.5 (n=1)         |
| Flash crowd           | live-trained PPO (graduated)                    | n/a               | 0.56 ± 0.77 (n=3) | 1.00 ± 0.00 (n=3) | 2.50 ± 10.76 (n=3)   | 40.5 ± 155.0 (n=3) |
| Flash crowd           | live-trained C-PPO (graduated, adaptive lambda) | n/a               | 0.46 ± 0.75 (n=3) | 1.00 ± 0.00 (n=3) | 0.83 ± 3.59 (n=3)    | 49.2 ± 142.6 (n=3) |
| Flash crowd           | sim-trained DQN (graduated)                     | n/a               | 0.21 ± 0.01 (n=5) | 0.39 ± 0.59 (n=5) | 1.50 ± 1.70 (n=5)    | 114.1 ± 1.9 (n=5)  |
| Flash crowd           | sim-trained PPO (binary)                        | n/a               | 0.19 ± 0.02 (n=5) | 0.00 ± 0.00 (n=5) | 3.50 ± 5.19 (n=5)    | 114.1 ± 2.9 (n=5)  |
| Flash crowd           | sim-trained PPO (graduated)                     | n/a               | 0.20 ± 0.01 (n=5) | 0.40 ± 0.68 (n=5) | 2.00 ± 2.60 (n=5)    | 114.7 ± 2.1 (n=5)  |
| Flash crowd           | sim-trained C-PPO (graduated, adaptive lambda)  | n/a               | 0.23 ± 0.10 (n=5) | 0.67 ± 0.58 (n=5) | 8.50 ± 21.90 (n=5)   | 114.5 ± 1.9 (n=5)  |
| Flash+attack          | Static 2.5 Mbps                                 | 0.97 ± 0.07 (n=5) | 0.95 ± 0.03 (n=5) | 0.62 ± 0.00 (n=5) | 60.00 ± 17.00 (n=5)  | 68.6 ± 27.7 (n=5)  |
| Flash+attack          | Static 5 Mbps                                   | 0.42 ± 0.46 (n=5) | 0.57 ± 0.18 (n=5) | 0.17 ± 0.26 (n=5) | 22.50 ± 38.39 (n=5)  | 61.2 ± 22.2 (n=5)  |
| Flash+attack          | live-trained DQN (graduated)                    | 0.45 ± 0.17 (n=3) | 0.61 ± 0.81 (n=3) | 0.81 ± 0.82 (n=3) | 0.00 ± 0.00 (n=3)    | 30.2 ± 88.5 (n=3)  |
| Flash+attack          | live-trained PPO (binary)                       | 1.00 ± 0.00 (n=3) | 0.98 ± 0.11 (n=3) | 0.90 ± 0.43 (n=3) | 88.33 ± 50.20 (n=3)  | 74.9 (n=1)         |
| Flash+attack          | live-trained PPO (graduated)                    | 0.49 ± 0.83 (n=3) | 0.70 ± 0.47 (n=3) | 1.00 ± 0.00 (n=3) | 1.67 ± 7.17 (n=3)    | 28.4 ± 104.1 (n=3) |
| Flash+attack          | live-trained C-PPO (graduated, adaptive lambda) | 0.45 ± 0.65 (n=3) | 0.63 ± 0.42 (n=3) | 1.00 ± 0.00 (n=3) | 3.33 ± 14.34 (n=3)   | 24.3 ± 71.9 (n=3)  |
| Flash+attack          | sim-trained DQN (graduated)                     | 1.00 ± 0.01 (n=5) | 0.31 ± 0.10 (n=5) | 0.78 ± 0.26 (n=5) | 20.00 ± 34.00 (n=5)  | 31.3 ± 47.4 (n=5)  |
| Flash+attack          | sim-trained PPO (binary)                        | 0.98 ± 0.06 (n=5) | 0.29 ± 0.19 (n=5) | 0.25 ± 0.22 (n=5) | 20.00 ± 34.00 (n=5)  | 81.8 ± 22.6 (n=5)  |
| Flash+attack          | sim-trained PPO (graduated)                     | 0.88 ± 0.27 (n=5) | 0.36 ± 0.18 (n=5) | 0.64 ± 0.42 (n=5) | 20.00 ± 34.00 (n=5)  | 55.2 ± 55.5 (n=5)  |
| Flash+attack          | sim-trained C-PPO (graduated, adaptive lambda)  | 0.80 ± 0.56 (n=5) | 0.32 ± 0.32 (n=5) | 0.81 ± 0.34 (n=5) | 28.00 ± 50.73 (n=5)  | 53.5 ± 111.0 (n=5) |
| Flash+attack, 9 hosts | Static 2.5 Mbps                                 | 0.58 ± 0.66 (n=5) | 0.73 ± 0.22 (n=5) | 0.37 ± 0.24 (n=5) | 46.00 ± 31.24 (n=5)  | 65.7 ± 16.9 (n=5)  |
| Flash+attack, 9 hosts | Static 5 Mbps                                   | 0.47 ± 0.57 (n=5) | 0.40 ± 0.23 (n=5) | 0.10 ± 0.13 (n=5) | 20.00 ± 32.63 (n=5)  | 81.4 ± 12.2 (n=5)  |
| Flash+attack, 9 hosts | live-trained DQN (graduated)                    | 0.70 ± 0.43 (n=3) | 0.67 ± 0.24 (n=3) | 0.75 ± 0.61 (n=3) | 46.67 ± 118.87 (n=3) | 47.7 ± 302.2 (n=2) |
| Flash+attack, 9 hosts | live-trained PPO (binary)                       | 1.00 ± 0.00 (n=3) | 0.88 ± 0.51 (n=3) | 0.86 ± 0.59 (n=3) | 82.50 ± 75.30 (n=3)  | 34.5 (n=1)         |
| Flash+attack, 9 hosts | live-trained PPO (graduated)                    | 0.70 ± 0.43 (n=3) | 0.71 ± 0.27 (n=3) | 1.00 ± 0.00 (n=3) | 18.33 ± 57.37 (n=3)  | 27.5 ± 99.2 (n=3)  |
| Flash+attack, 9 hosts | live-trained C-PPO (graduated, adaptive lambda) | 0.64 ± 0.79 (n=3) | 0.59 ± 0.44 (n=3) | 1.00 ± 0.00 (n=3) | 23.33 ± 100.40 (n=3) | 40.6 ± 85.8 (n=3)  |
| Flash+attack, 9 hosts | sim-trained DQN (graduated)                     | 1.00 ± 0.00 (n=5) | 0.47 ± 0.20 (n=5) | 0.72 ± 0.33 (n=5) | 50.00 ± 43.89 (n=5)  | 62.4 ± 13.3 (n=4)  |
| Flash+attack, 9 hosts | sim-trained PPO (binary)                        | 1.00 ± 0.00 (n=5) | 0.42 ± 0.18 (n=5) | 0.35 ± 0.18 (n=5) | 50.50 ± 42.80 (n=5)  | 77.7 ± 26.3 (n=4)  |
| Flash+attack, 9 hosts | sim-trained PPO (graduated)                     | 1.00 ± 0.00 (n=5) | 0.45 ± 0.28 (n=5) | 0.54 ± 0.46 (n=5) | 57.00 ± 48.00 (n=5)  | 59.9 ± 30.8 (n=4)  |
| Flash+attack, 9 hosts | sim-trained C-PPO (graduated, adaptive lambda)  | 1.00 ± 0.00 (n=5) | 0.45 ± 0.22 (n=5) | 0.72 ± 0.48 (n=5) | 50.50 ± 43.91 (n=5)  | 74.9 ± 27.3 (n=4)  |
| method                                                   | condition             |   n_seeds |   sim_ben_loss |   live_ben_loss |   live_minus_sim |
|:---------------------------------------------------------|:----------------------|----------:|---------------:|----------------:|-----------------:|
| sim-trained DQN (graduated)                              | Volumetric            |         5 |          0.191 |           0.377 |            0.187 |
| sim-trained DQN (graduated)                              | Pulsing               |         5 |          0.109 |           0.097 |           -0.012 |
| sim-trained DQN (graduated)                              | Flash crowd           |         5 |          0.21  |           0.206 |           -0.004 |
| sim-trained DQN (graduated)                              | Flash+attack          |         5 |          0.195 |           0.314 |            0.119 |
| sim-trained DQN (graduated)                              | Flash+attack, 9 hosts |         5 |          0.217 |           0.47  |            0.253 |
| sim-trained PPO (binary)                                 | Volumetric            |         5 |          0.166 |           0.422 |            0.257 |
| sim-trained PPO (binary)                                 | Pulsing               |         5 |          0.108 |           0.222 |            0.114 |
| sim-trained PPO (binary)                                 | Flash crowd           |         5 |          0.21  |           0.195 |           -0.015 |
| sim-trained PPO (binary)                                 | Flash+attack          |         5 |          0.203 |           0.29  |            0.087 |
| sim-trained PPO (binary)                                 | Flash+attack, 9 hosts |         5 |          0.215 |           0.42  |            0.205 |
| sim-trained PPO (graduated)                              | Volumetric            |         5 |          0.227 |           0.315 |            0.089 |
| sim-trained PPO (graduated)                              | Pulsing               |         5 |          0.099 |           0.1   |            0.001 |
| sim-trained PPO (graduated)                              | Flash crowd           |         5 |          0.211 |           0.196 |           -0.016 |
| sim-trained PPO (graduated)                              | Flash+attack          |         5 |          0.278 |           0.362 |            0.084 |
| sim-trained PPO (graduated)                              | Flash+attack, 9 hosts |         5 |          0.251 |           0.453 |            0.202 |
| sim-trained C-PPO (graduated, adaptive lambda)           | Volumetric            |         5 |          0.217 |           0.356 |            0.14  |
| sim-trained C-PPO (graduated, adaptive lambda)           | Pulsing               |         5 |          0.1   |           0.084 |           -0.016 |
| sim-trained C-PPO (graduated, adaptive lambda)           | Flash crowd           |         5 |          0.232 |           0.231 |           -0.001 |
| sim-trained C-PPO (graduated, adaptive lambda)           | Flash+attack          |         5 |          0.257 |           0.316 |            0.059 |
| sim-trained C-PPO (graduated, adaptive lambda)           | Flash+attack, 9 hosts |         5 |          0.227 |           0.452 |            0.225 |
| sim-trained rate-only DQN (graduated)                    | Volumetric            |         5 |          0.255 |           0.417 |            0.162 |
| sim-trained rate-only DQN (graduated)                    | Pulsing               |         5 |          0.174 |           0.238 |            0.065 |
| sim-trained rate-only DQN (graduated)                    | Flash crowd           |         5 |          0.344 |           0.309 |           -0.035 |
| sim-trained rate-only DQN (graduated)                    | Flash+attack          |         5 |          0.303 |           0.329 |            0.027 |
| sim-trained rate-only DQN (graduated)                    | Flash+attack, 9 hosts |         5 |          0.429 |           0.386 |           -0.043 |
| sim-trained rate-only PPO (binary)                       | Volumetric            |         5 |          0.478 |           0.63  |            0.152 |
| sim-trained rate-only PPO (binary)                       | Pulsing               |         5 |          0.439 |           0.412 |           -0.026 |
| sim-trained rate-only PPO (binary)                       | Flash crowd           |         5 |          0.434 |           0.444 |            0.01  |
| sim-trained rate-only PPO (binary)                       | Flash+attack          |         5 |          0.723 |           0.816 |            0.092 |
| sim-trained rate-only PPO (binary)                       | Flash+attack, 9 hosts |         5 |          0.669 |           0.506 |           -0.163 |
| sim-trained rate-only PPO (graduated)                    | Volumetric            |         5 |          0.298 |           0.22  |           -0.078 |
| sim-trained rate-only PPO (graduated)                    | Pulsing               |         5 |          0.19  |           0.14  |           -0.05  |
| sim-trained rate-only PPO (graduated)                    | Flash crowd           |         5 |          0.238 |           0.197 |           -0.041 |
| sim-trained rate-only PPO (graduated)                    | Flash+attack          |         5 |          0.52  |           0.373 |           -0.147 |
| sim-trained rate-only PPO (graduated)                    | Flash+attack, 9 hosts |         5 |          0.621 |           0.518 |           -0.103 |
| sim-trained rate-only C-PPO (graduated, adaptive lambda) | Volumetric            |         5 |          0.357 |           0.298 |           -0.059 |
| sim-trained rate-only C-PPO (graduated, adaptive lambda) | Pulsing               |         5 |          0.241 |           0.209 |           -0.032 |
| sim-trained rate-only C-PPO (graduated, adaptive lambda) | Flash crowd           |         5 |          0.263 |           0.238 |           -0.025 |
| sim-trained rate-only C-PPO (graduated, adaptive lambda) | Flash+attack          |         5 |          0.564 |           0.574 |            0.01  |
| sim-trained rate-only C-PPO (graduated, adaptive lambda) | Flash+attack, 9 hosts |         5 |          0.634 |           0.496 |           -0.137 |
| Static 2.5 Mbps                                          | Volumetric            |         5 |          0.523 |           0.733 |            0.211 |
| Static 2.5 Mbps                                          | Pulsing               |         5 |          0.485 |           0.651 |            0.166 |
| Static 2.5 Mbps                                          | Flash crowd           |         5 |          0.751 |           0.973 |            0.221 |
| Static 2.5 Mbps                                          | Flash+attack          |         5 |          0.836 |           0.953 |            0.117 |
| Static 2.5 Mbps                                          | Flash+attack, 9 hosts |         5 |          0.578 |           0.729 |            0.151 |
| Static 5 Mbps                                            | Volumetric            |         5 |          0.233 |           0.33  |            0.097 |
| Static 5 Mbps                                            | Pulsing               |         5 |          0.248 |           0.236 |           -0.012 |
| Static 5 Mbps                                            | Flash crowd           |         5 |          0.243 |           0.194 |           -0.049 |
| Static 5 Mbps                                            | Flash+attack          |         5 |          0.535 |           0.571 |            0.036 |
| Static 5 Mbps                                            | Flash+attack, 9 hosts |         5 |          0.573 |           0.399 |           -0.173 |
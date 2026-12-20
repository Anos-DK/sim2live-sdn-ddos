| contrast                                               | condition             | d_ben_loss           | ben_loss_CI_excludes_0   | d_mitigation         | mitigation_CI_excludes_0   |
|:-------------------------------------------------------|:----------------------|:---------------------|:-------------------------|:---------------------|:---------------------------|
| P1 sim-trained dqn (full) - static 5 Mbps              | Volumetric            | 0.047 ± 0.153 (n=5)  | no                       | 0.584 ± 0.466 (n=5)  | YES                        |
| P1 sim-trained dqn (full) - static 5 Mbps              | Pulsing               | -0.139 ± 0.218 (n=5) | no                       | 0.736 ± 0.122 (n=5)  | YES                        |
| P1 sim-trained dqn (full) - static 5 Mbps              | Flash crowd           | 0.012 ± 0.018 (n=5)  | no                       | n/a                  |                            |
| P1 sim-trained dqn (full) - static 5 Mbps              | Flash+attack          | -0.257 ± 0.149 (n=5) | YES                      | 0.580 ± 0.463 (n=5)  | YES                        |
| P1 sim-trained dqn (full) - static 5 Mbps              | Flash+attack, 9 hosts | 0.071 ± 0.247 (n=5)  | no                       | 0.528 ± 0.575 (n=5)  | no                         |
| P1r sim-trained dqn (rate-only) - static 5 Mbps        | Volumetric            | 0.087 ± 0.342 (n=5)  | no                       | 0.443 ± 0.479 (n=5)  | no                         |
| P1r sim-trained dqn (rate-only) - static 5 Mbps        | Pulsing               | 0.002 ± 0.322 (n=5)  | no                       | 0.661 ± 0.095 (n=5)  | YES                        |
| P1r sim-trained dqn (rate-only) - static 5 Mbps        | Flash crowd           | 0.115 ± 0.143 (n=5)  | no                       | n/a                  |                            |
| P1r sim-trained dqn (rate-only) - static 5 Mbps        | Flash+attack          | -0.242 ± 0.371 (n=5) | no                       | 0.453 ± 0.429 (n=5)  | YES                        |
| P1r sim-trained dqn (rate-only) - static 5 Mbps        | Flash+attack, 9 hosts | -0.013 ± 0.307 (n=5) | no                       | 0.159 ± 0.409 (n=5)  | no                         |
| P4 sim-trained - live-trained, dqn                     | Volumetric            | -0.099 ± 0.822 (n=3) | no                       | 0.552 ± 0.175 (n=3)  | YES                        |
| P4 sim-trained - live-trained, dqn                     | Pulsing               | -0.391 ± 0.856 (n=3) | no                       | 0.388 ± 0.327 (n=3)  | YES                        |
| P4 sim-trained - live-trained, dqn                     | Flash crowd           | -0.389 ± 0.852 (n=3) | no                       | n/a                  |                            |
| P4 sim-trained - live-trained, dqn                     | Flash+attack          | -0.334 ± 0.860 (n=3) | no                       | 0.550 ± 0.171 (n=3)  | YES                        |
| P4 sim-trained - live-trained, dqn                     | Flash+attack, 9 hosts | -0.091 ± 0.071 (n=3) | YES                      | 0.302 ± 0.430 (n=3)  | no                         |
| P1 sim-trained ppo_binary (full) - static 5 Mbps       | Volumetric            | 0.092 ± 0.176 (n=5)  | no                       | 0.566 ± 0.520 (n=5)  | YES                        |
| P1 sim-trained ppo_binary (full) - static 5 Mbps       | Pulsing               | -0.014 ± 0.303 (n=5) | no                       | 0.787 ± 0.238 (n=5)  | YES                        |
| P1 sim-trained ppo_binary (full) - static 5 Mbps       | Flash crowd           | 0.001 ± 0.012 (n=5)  | no                       | n/a                  |                            |
| P1 sim-trained ppo_binary (full) - static 5 Mbps       | Flash+attack          | -0.281 ± 0.146 (n=5) | YES                      | 0.561 ± 0.517 (n=5)  | YES                        |
| P1 sim-trained ppo_binary (full) - static 5 Mbps       | Flash+attack, 9 hosts | 0.020 ± 0.220 (n=5)  | no                       | 0.528 ± 0.575 (n=5)  | no                         |
| P1r sim-trained ppo_binary (rate-only) - static 5 Mbps | Volumetric            | 0.300 ± 0.475 (n=5)  | no                       | 0.119 ± 0.552 (n=5)  | no                         |
| P1r sim-trained ppo_binary (rate-only) - static 5 Mbps | Pulsing               | 0.177 ± 0.453 (n=5)  | no                       | 0.228 ± 0.473 (n=5)  | no                         |
| P1r sim-trained ppo_binary (rate-only) - static 5 Mbps | Flash crowd           | 0.250 ± 0.457 (n=5)  | no                       | n/a                  |                            |
| P1r sim-trained ppo_binary (rate-only) - static 5 Mbps | Flash+attack          | 0.244 ± 0.238 (n=5)  | YES                      | 0.105 ± 0.557 (n=5)  | no                         |
| P1r sim-trained ppo_binary (rate-only) - static 5 Mbps | Flash+attack, 9 hosts | 0.107 ± 0.194 (n=5)  | no                       | 0.100 ± 0.277 (n=5)  | no                         |
| P4 sim-trained - live-trained, ppo_binary              | Volumetric            | -0.441 ± 0.929 (n=3) | no                       | 0.000 ± 0.000 (n=3)  | no                         |
| P4 sim-trained - live-trained, ppo_binary              | Pulsing               | -0.467 ± 1.080 (n=3) | no                       | 0.070 ± 0.301 (n=3)  | no                         |
| P4 sim-trained - live-trained, ppo_binary              | Flash crowd           | -0.729 ± 0.304 (n=3) | YES                      | n/a                  |                            |
| P4 sim-trained - live-trained, ppo_binary              | Flash+attack          | -0.769 ± 0.135 (n=3) | YES                      | -0.000 ± 0.000 (n=3) | no                         |
| P4 sim-trained - live-trained, ppo_binary              | Flash+attack, 9 hosts | -0.369 ± 0.680 (n=3) | no                       | 0.000 ± 0.000 (n=3)  | no                         |
| P1 sim-trained ppo_grad (full) - static 5 Mbps         | Volumetric            | -0.015 ± 0.281 (n=5) | no                       | 0.466 ± 0.611 (n=5)  | no                         |
| P1 sim-trained ppo_grad (full) - static 5 Mbps         | Pulsing               | -0.136 ± 0.214 (n=5) | no                       | 0.774 ± 0.269 (n=5)  | YES                        |
| P1 sim-trained ppo_grad (full) - static 5 Mbps         | Flash crowd           | 0.001 ± 0.021 (n=5)  | no                       | n/a                  |                            |
| P1 sim-trained ppo_grad (full) - static 5 Mbps         | Flash+attack          | -0.209 ± 0.028 (n=5) | YES                      | 0.461 ± 0.607 (n=5)  | no                         |
| P1 sim-trained ppo_grad (full) - static 5 Mbps         | Flash+attack, 9 hosts | 0.054 ± 0.328 (n=5)  | no                       | 0.528 ± 0.575 (n=5)  | no                         |
| P1r sim-trained ppo_grad (rate-only) - static 5 Mbps   | Volumetric            | -0.110 ± 0.129 (n=5) | no                       | 0.028 ± 0.107 (n=5)  | no                         |
| P1r sim-trained ppo_grad (rate-only) - static 5 Mbps   | Pulsing               | -0.096 ± 0.169 (n=5) | no                       | 0.194 ± 0.348 (n=5)  | no                         |
| P1r sim-trained ppo_grad (rate-only) - static 5 Mbps   | Flash crowd           | 0.003 ± 0.029 (n=5)  | no                       | n/a                  |                            |
| P1r sim-trained ppo_grad (rate-only) - static 5 Mbps   | Flash+attack          | -0.198 ± 0.253 (n=5) | no                       | 0.024 ± 0.114 (n=5)  | no                         |
| P1r sim-trained ppo_grad (rate-only) - static 5 Mbps   | Flash+attack, 9 hosts | 0.119 ± 0.391 (n=5)  | no                       | -0.008 ± 0.014 (n=5) | no                         |
| P4 sim-trained - live-trained, ppo_grad                | Volumetric            | -0.248 ± 0.272 (n=3) | no                       | 0.514 ± 0.827 (n=3)  | no                         |
| P4 sim-trained - live-trained, ppo_grad                | Pulsing               | -0.395 ± 0.866 (n=3) | no                       | 0.639 ± 0.798 (n=3)  | no                         |
| P4 sim-trained - live-trained, ppo_grad                | Flash crowd           | -0.367 ± 0.754 (n=3) | no                       | n/a                  |                            |
| P4 sim-trained - live-trained, ppo_grad                | Flash+attack          | -0.441 ± 0.445 (n=3) | no                       | 0.514 ± 0.827 (n=3)  | no                         |
| P4 sim-trained - live-trained, ppo_grad                | Flash+attack, 9 hosts | -0.102 ± 0.177 (n=3) | no                       | 0.302 ± 0.432 (n=3)  | no                         |
| P1 sim-trained cppo (full) - static 5 Mbps             | Volumetric            | 0.026 ± 0.254 (n=5)  | no                       | 0.339 ± 0.962 (n=5)  | no                         |
| P1 sim-trained cppo (full) - static 5 Mbps             | Pulsing               | -0.152 ± 0.209 (n=5) | no                       | 0.745 ± 0.286 (n=5)  | YES                        |
| P1 sim-trained cppo (full) - static 5 Mbps             | Flash crowd           | 0.036 ± 0.095 (n=5)  | no                       | n/a                  |                            |
| P1 sim-trained cppo (full) - static 5 Mbps             | Flash+attack          | -0.255 ± 0.252 (n=5) | YES                      | 0.384 ± 0.985 (n=5)  | no                         |
| P1 sim-trained cppo (full) - static 5 Mbps             | Flash+attack, 9 hosts | 0.052 ± 0.317 (n=5)  | no                       | 0.528 ± 0.575 (n=5)  | no                         |
| P1r sim-trained cppo (rate-only) - static 5 Mbps       | Volumetric            | -0.032 ± 0.106 (n=5) | no                       | -0.038 ± 0.305 (n=5) | no                         |
| P1r sim-trained cppo (rate-only) - static 5 Mbps       | Pulsing               | -0.027 ± 0.221 (n=5) | no                       | 0.266 ± 0.435 (n=5)  | no                         |
| P1r sim-trained cppo (rate-only) - static 5 Mbps       | Flash crowd           | 0.044 ± 0.136 (n=5)  | no                       | n/a                  |                            |
| P1r sim-trained cppo (rate-only) - static 5 Mbps       | Flash+attack          | 0.003 ± 0.113 (n=5)  | no                       | -0.045 ± 0.311 (n=5) | no                         |
| P1r sim-trained cppo (rate-only) - static 5 Mbps       | Flash+attack, 9 hosts | 0.097 ± 0.298 (n=5)  | no                       | -0.060 ± 0.167 (n=5) | no                         |
| P4 sim-trained - live-trained, cppo                    | Volumetric            | -0.143 ± 0.892 (n=3) | no                       | 0.461 ± 0.946 (n=3)  | no                         |
| P4 sim-trained - live-trained, cppo                    | Pulsing               | -0.296 ± 0.724 (n=3) | no                       | 0.621 ± 0.862 (n=3)  | no                         |
| P4 sim-trained - live-trained, cppo                    | Flash crowd           | -0.209 ± 0.945 (n=3) | no                       | n/a                  |                            |
| P4 sim-trained - live-trained, cppo                    | Flash+attack          | -0.444 ± 0.712 (n=3) | no                       | 0.549 ± 0.654 (n=3)  | no                         |
| P4 sim-trained - live-trained, cppo                    | Flash+attack, 9 hosts | -0.021 ± 0.550 (n=3) | no                       | 0.358 ± 0.785 (n=3)  | no                         |
| P2 graduated - binary PPO (full)                       | Volumetric            | -0.107 ± 0.328 (n=5) | no                       | -0.100 ± 0.277 (n=5) | no                         |
| P2 graduated - binary PPO (full)                       | Pulsing               | -0.122 ± 0.202 (n=5) | no                       | -0.013 ± 0.035 (n=5) | no                         |
| P2 graduated - binary PPO (full)                       | Flash crowd           | 0.001 ± 0.023 (n=5)  | no                       | n/a                  |                            |
| P2 graduated - binary PPO (full)                       | Flash+attack          | 0.072 ± 0.138 (n=5)  | no                       | -0.100 ± 0.277 (n=5) | no                         |
| P2 graduated - binary PPO (full)                       | Flash+attack, 9 hosts | 0.034 ± 0.175 (n=5)  | no                       | -0.000 ± 0.000 (n=5) | no                         |
| P2r graduated - binary PPO (rate-only)                 | Volumetric            | -0.409 ± 0.533 (n=5) | no                       | -0.091 ± 0.481 (n=5) | no                         |
| P2r graduated - binary PPO (rate-only)                 | Pulsing               | -0.273 ± 0.413 (n=5) | no                       | -0.034 ± 0.690 (n=5) | no                         |
| P2r graduated - binary PPO (rate-only)                 | Flash crowd           | -0.247 ± 0.472 (n=5) | no                       | n/a                  |                            |
| P2r graduated - binary PPO (rate-only)                 | Flash+attack          | -0.443 ± 0.344 (n=5) | YES                      | -0.081 ± 0.482 (n=5) | no                         |
| P2r graduated - binary PPO (rate-only)                 | Flash+attack, 9 hosts | 0.012 ± 0.503 (n=5)  | no                       | -0.108 ± 0.282 (n=5) | no                         |
| P3 C-PPO - graduated PPO fixed (full)                  | Volumetric            | 0.041 ± 0.332 (n=5)  | no                       | -0.127 ± 0.626 (n=5) | no                         |
| P3 C-PPO - graduated PPO fixed (full)                  | Pulsing               | -0.017 ± 0.038 (n=5) | no                       | -0.029 ± 0.097 (n=5) | no                         |
| P3 C-PPO - graduated PPO fixed (full)                  | Flash crowd           | 0.035 ± 0.093 (n=5)  | no                       | n/a                  |                            |
| P3 C-PPO - graduated PPO fixed (full)                  | Flash+attack          | -0.046 ± 0.238 (n=5) | no                       | -0.078 ± 0.623 (n=5) | no                         |
| P3 C-PPO - graduated PPO fixed (full)                  | Flash+attack, 9 hosts | -0.002 ± 0.084 (n=5) | no                       | 0.000 ± 0.000 (n=5)  | no                         |
| P3r C-PPO - graduated PPO fixed (rate-only)            | Volumetric            | 0.078 ± 0.140 (n=5)  | no                       | -0.066 ± 0.288 (n=5) | no                         |
| P3r C-PPO - graduated PPO fixed (rate-only)            | Pulsing               | 0.069 ± 0.182 (n=5)  | no                       | 0.072 ± 0.177 (n=5)  | no                         |
| P3r C-PPO - graduated PPO fixed (rate-only)            | Flash crowd           | 0.041 ± 0.137 (n=5)  | no                       | n/a                  |                            |
| P3r C-PPO - graduated PPO fixed (rate-only)            | Flash+attack          | 0.201 ± 0.213 (n=5)  | no                       | -0.069 ± 0.290 (n=5) | no                         |
| P3r C-PPO - graduated PPO fixed (rate-only)            | Flash+attack, 9 hosts | -0.022 ± 0.109 (n=5) | no                       | -0.053 ± 0.156 (n=5) | no                         |
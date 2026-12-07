# Scheduling, budgets and ablations (CPU backend)

Fixed total budgets, not per-receiver budgets. Equal nominal budgets do not imply equal measured cost.

| Family | Method | n | Channel NMSE mean | Missing path-frames total | Attempts mean | Max service gap (frames) | FULL calls mean | Process s mean | Risk+allocation s mean | FULL refresh reasons (all runs) |
|---|---|---|---|---|---|---|---|---|---|---|
| p9-scheduling-0 | RR-b1 | 5 | 8.9264e-10 | 0 | 15 | 9 | 2 | 4.794 | 0.01295 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | ADAPT-b1 | 5 | 8.9264e-10 | 0 | 15 | 9 | 2 | 5.2 | 0.01243 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | RR-b6 | 5 | 8.9264e-10 | 0 | 35.6 | 9 | 2 | 4.522 | 0.01235 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | ADAPT-b6 | 5 | 8.9264e-10 | 0 | 35.6 | 9 | 2 | 5.196 | 0.0119 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | ADAPT-no-age-b6 | 5 | 8.9264e-10 | 0 | 35.6 | 9 | 2 | 5.049 | 0.01265 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | ADAPT-no-quality-b6 | 5 | 8.9264e-10 | 0 | 35.6 | 9 | 2 | 5.556 | 0.0134 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | RR-b24 | 5 | 8.9264e-10 | 0 | 35.6 | 9 | 2 | 4.876 | 0.01227 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | ADAPT-b24 | 5 | 8.9264e-10 | 0 | 35.6 | 9 | 2 | 5.121 | 0.0127 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-0 | DISCOVER-b6 | 5 | 9.2884e-10 | 0 | 38.6 | undefined | 1 | 4.779 | 0 | initial_full_solve=5 |
| p9-scheduling-0 | REFIT | 5 | 0.01907 | 113 | 0 | undefined | 1 | 4.553 | 0 | initial_full_solve=5 |
| p9-scheduling-1 | RR-b1 | 5 | 5.2602e-04 | 15 | 15 | 4 | 2 | 6.87 | 0.01636 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | ADAPT-b1 | 5 | 5.2602e-04 | 15 | 15 | 4 | 2 | 6.763 | 0.01678 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | RR-b6 | 5 | 2.0744e-04 | 6 | 89 | 2 | 2 | 6.999 | 0.01691 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | ADAPT-b6 | 5 | 4.9034e-04 | 14 | 90 | 2 | 2 | 7.185 | 0.01708 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | ADAPT-no-age-b6 | 5 | 4.9034e-04 | 14 | 90 | 2 | 2 | 7.243 | 0.01666 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | ADAPT-no-quality-b6 | 5 | 4.9034e-04 | 14 | 90 | 2 | 2 | 6.946 | 0.01662 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | RR-b24 | 5 | 2.0744e-04 | 6 | 349 | 2 | 2 | 7.415 | 0.01639 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | ADAPT-b24 | 5 | 6.8579e-05 | 2 | 356.6 | 2 | 2 | 7.623 | 0.01735 | initial_full_solve=5; quality_max_refresh_age=5 |
| p9-scheduling-1 | DISCOVER-b6 | 5 | 1.8556e-08 | 0 | 96 | undefined | 1 | 6.911 | 0 | initial_full_solve=5 |
| p9-scheduling-1 | REFIT | 5 | 0.001233 | 35 | 0 | undefined | 1 | 7.324 | 0 | initial_full_solve=5 |

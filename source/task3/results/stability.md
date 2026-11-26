Up to 20 runs per configuration; seed k shuffles the variable order used by static ordering and by MRV tie-breaking. A configuration stops after 3 runs that hit the time limit; 'Solved' counts runs finished within the limit.

| Puzzle | Configuration | Solved | Same solution | Time (ms) | Max time (ms) | Assignments min / mean / max | Backtracks (mean) |
|---|---|---:|---|---:|---:|---:|---:|
| example_5x5 | Plain BT | 20/20 | yes | 17.48 ± 20.98 | 76.28 | 12 / 853.1 / 3458 | 841.1 |
| example_5x5 | BT + combo domains | 20/20 | yes | 5.59 ± 5.48 | 18.41 | 12 / 422.4 / 1123 | 410.4 |
| example_5x5 | FC | 20/20 | yes | 0.89 ± 0.42 | 2.16 | 12 / 25.8 / 46 | 13.8 |
| example_5x5 | FC + MRV | 20/20 | yes | 0.49 ± 0.10 | 0.63 | 12 / 12.2 / 15 | 0.2 |
| example_5x5 | FC + MRV + LCV | 20/20 | yes | 0.51 ± 0.10 | 0.67 | 12 / 12.2 / 15 | 0.1 |
| example_5x5 | AC-3 + MAC | 20/20 | yes | 0.65 ± 0.19 | 1.46 | 12 / 12 / 12 | 0 |
| example_5x5 | AC-3 + MAC + MRV/Deg + LCV | 20/20 | yes | 0.65 ± 0.04 | 0.73 | 12 / 12 / 12 | 0 |
| test_9x9 | Plain BT | 0/3 | - | 2000.05 ± 0.01 | 2000.06 | 70795 / 73212 / 75853 | 73194.7 |
| test_9x9 | BT + combo domains | 0/3 | - | 2000.04 ± 0.01 | 2000.05 | 112243 / 113380 / 114832 | 113362.7 |
| test_9x9 | FC | 19/20 | yes | 499.93 ± 595.80 | 2000.13 | 110 / 12247.5 / 61909 | 12201.3 |
| test_9x9 | FC + MRV | 20/20 | yes | 4.37 ± 0.96 | 6.27 | 48 / 68.8 / 93 | 20.9 |
| test_9x9 | FC + MRV + LCV | 20/20 | yes | 5.48 ± 1.50 | 8.07 | 48 / 68.2 / 106 | 20.2 |
| test_9x9 | AC-3 + MAC | 20/20 | yes | 4.08 ± 0.40 | 5.57 | 48 / 48 / 48 | 0 |
| test_9x9 | AC-3 + MAC + MRV/Deg + LCV | 20/20 | yes | 4.76 ± 0.29 | 5.55 | 48 / 48 / 48 | 0 |

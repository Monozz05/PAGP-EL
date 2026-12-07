# Numerical agreement with paired FULL (run-level)

Run NMSE pools channel energy over receivers, frames and 5 offsets; matched metrics use uniquely matched paths only. Precision/recall are relative to finite-budget FULL, not physical truth.

| Family | Scene | Method | Backend | n runs | Channel NMSE mean | median | max | Matched coef. NMSE mean | Recall mean | Precision mean | Missing path-frames | Additional path-frames | Ambiguous ref. path-frames | Max refl.-point err (m) | Max |delay err| (s) | Max |power err| (dB) | Unmatched ref. energy ratio mean | Undefined power comparisons |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| p9-heldout-0 | dynamic-reflection | ADAPT-b6 | CPU | 5 | 1.0472e-09 | 9.4228e-10 | 1.4152e-09 | 9.8005e-10 | 1 | 1 | 0 | 0 | 0 | 6.0983e-05 | 1.0291e-14 | 7.2487e-06 | 0 | 0 |
| p9-heldout-0 | dynamic-reflection | ADAPT-b6 | CUDA | 5 | 1.0472e-09 | 9.4228e-10 | 1.4152e-09 | 9.8005e-10 | 1 | 1 | 0 | 0 | 0 | 6.0983e-05 | 1.0291e-14 | 7.2487e-06 | 0 | 0 |
| p9-heldout-0 | dynamic-reflection | DISCOVER-b6 | CPU | 5 | 1.1317e-09 | 1.1107e-09 | 1.5276e-09 | 1.0601e-09 | 1 | 1 | 0 | 0 | 0 | 6.0983e-05 | 1.0291e-14 | 7.2487e-06 | 0 | 0 |
| p9-heldout-0 | dynamic-reflection | REFIT | CPU | 5 | 1.1317e-09 | 1.1107e-09 | 1.5276e-09 | 1.0601e-09 | 1 | 1 | 0 | 0 | 0 | 6.0983e-05 | 1.0291e-14 | 7.2487e-06 | 0 | 0 |
| p9-heldout-0 | dynamic-reflection | RR-b6 | CPU | 5 | 1.0472e-09 | 9.4228e-10 | 1.4152e-09 | 9.8005e-10 | 1 | 1 | 0 | 0 | 0 | 6.0983e-05 | 1.0291e-14 | 7.2487e-06 | 0 | 0 |
| p9-heldout-1 | dynamic-obstruction | ADAPT-b6 | CPU | 5 | 4.3112e-09 | 1.4796e-09 | 1.4123e-08 | 4.3111e-09 | 1 | 1 | 0 | 0 | 0 | 0 | 6.7542e-15 | 1.1081e-06 | 0 | 59 |
| p9-heldout-1 | dynamic-obstruction | ADAPT-b6 | CUDA | 5 | 4.3112e-09 | 1.4796e-09 | 1.4123e-08 | 4.3111e-09 | 1 | 1 | 0 | 0 | 0 | 0 | 6.7542e-15 | 1.1081e-06 | 0 | 59 |
| p9-heldout-1 | dynamic-obstruction | DISCOVER-b6 | CPU | 5 | 4.8285e-09 | 1.6572e-09 | 1.5818e-08 | 4.8285e-09 | 1 | 1 | 0 | 0 | 0 | 0 | 6.7542e-15 | 1.1081e-06 | 0 | 59 |
| p9-heldout-1 | dynamic-obstruction | REFIT | CPU | 5 | 0.8561 | 0.8621 | 0.8667 | 3.7667e-09 | 0.1439 | 1 | 125 | 0 | 0 | 0 | 6.7542e-15 | 1.1081e-06 | 0.8561 | 184 |
| p9-heldout-1 | dynamic-obstruction | RR-b6 | CPU | 5 | 4.3112e-09 | 1.4796e-09 | 1.4123e-08 | 4.3111e-09 | 1 | 1 | 0 | 0 | 0 | 0 | 6.7542e-15 | 1.1081e-06 | 0 | 59 |
| p9-heldout-2 | B-300 | ADAPT-b6 | CPU | 5 | 1.9531e-05 | 1.5739e-08 | 4.8829e-05 | 1.3697e-08 | 0.9987 | 1 | 2 | 0 | 0 | 1.9900e-04 | 5.2905e-14 | 0.1028 | 1.8364e-05 | 0 |
| p9-heldout-2 | B-300 | ADAPT-b6 | CUDA | 5 | 1.9531e-05 | 1.5739e-08 | 4.8829e-05 | 1.3697e-08 | 0.9987 | 1 | 2 | 0 | 0 | 1.9900e-04 | 5.2905e-14 | 0.1028 | 1.8364e-05 | 0 |
| p9-heldout-2 | B-300 | DISCOVER-b6 | CPU | 5 | 6.6866e-06 | 1.6397e-08 | 1.6726e-05 | 1.4631e-08 | 0.9975 | 1 | 4 | 0 | 0 | 1.9900e-04 | 5.5005e-14 | 0.0174 | 6.2781e-06 | 0 |
| p9-heldout-2 | B-300 | REFIT | CPU | 5 | 2.7722e-05 | 1.6397e-08 | 9.9092e-05 | 1.4623e-08 | 0.9962 | 1 | 6 | 0 | 0 | 1.9900e-04 | 5.5005e-14 | 0.1206 | 2.4642e-05 | 0 |
| p9-heldout-2 | B-300 | RR-b6 | CPU | 5 | 2.7721e-05 | 1.5739e-08 | 9.9091e-05 | 1.3697e-08 | 0.9962 | 1 | 6 | 0 | 0 | 1.9900e-04 | 5.2905e-14 | 0.1206 | 2.4642e-05 | 0 |
| p9-heldout-3 | B-1200 | ADAPT-b6 | CPU | 5 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2402 |
| p9-heldout-3 | B-1200 | ADAPT-b6 | CUDA | 5 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2402 |
| p9-physics-free | dynamic-free-space | DISTANCE | CPU | 1 | 2.6016e-09 | 2.6016e-09 | 2.6016e-09 | 2.6016e-09 | 1 | 1 | 0 | 0 | 0 | 0 | 7.4230e-15 | 2.6224e-06 | 0 | 0 |
| p9-physics-free | dynamic-free-space | REFIT | CPU | 1 | 2.7879e-09 | 2.7879e-09 | 2.7879e-09 | 2.7879e-09 | 1 | 1 | 0 | 0 | 0 | 0 | 7.4230e-15 | 2.9615e-06 | 0 | 0 |
| p9-physics-planar | dynamic-reflection | DISTANCE | CPU | 5 | 3.0962e-04 | 3.2049e-04 | 3.5422e-04 | 3.1347e-04 | 1 | 1 | 0 | 0 | 0 | 3.3479e-05 | 1.1428e-14 | 0.1155 | 0 | 0 |
| p9-physics-planar | dynamic-reflection | REFIT | CPU | 5 | 4.0299e-09 | 4.3830e-09 | 6.0545e-09 | 4.0575e-09 | 1 | 1 | 0 | 0 | 0 | 3.3479e-05 | 1.1428e-14 | 5.0585e-06 | 0 | 0 |
| p9-physics-urban | B-300 | DISTANCE | CPU | 5 | 0.005693 | 0.005773 | 0.006699 | 0.005708 | 1 | 1 | 0 | 0 | 0 | 1.4870e-04 | 5.8289e-14 | 0.1764 | 0 | 0 |
| p9-physics-urban | B-300 | REFIT | CPU | 5 | 1.9566e-08 | 1.8802e-08 | 2.4148e-08 | 1.9780e-08 | 1 | 1 | 0 | 0 | 0 | 1.4870e-04 | 5.8289e-14 | 2.2791e-05 | 0 | 0 |
| p9-scheduling-0 | dynamic-reflection | ADAPT-b6 | CPU | 5 | 8.9264e-10 | 7.9673e-10 | 1.1752e-09 | 8.3874e-10 | 1 | 1 | 0 | 0 | 0 | 5.9982e-05 | 8.1653e-15 | 6.7625e-06 | 0 | 0 |
| p9-scheduling-0 | dynamic-reflection | ADAPT-b6 | CUDA | 5 | 8.9264e-10 | 7.9673e-10 | 1.1752e-09 | 8.3874e-10 | 1 | 1 | 0 | 0 | 0 | 5.9982e-05 | 8.1653e-15 | 6.7625e-06 | 0 | 0 |
| p9-scheduling-0 | dynamic-reflection | ADAPT-no-age-b6 | CPU | 5 | 8.9264e-10 | 7.9673e-10 | 1.1752e-09 | 8.3874e-10 | 1 | 1 | 0 | 0 | 0 | 5.9982e-05 | 8.1653e-15 | 6.7625e-06 | 0 | 0 |
| p9-scheduling-0 | dynamic-reflection | ADAPT-no-quality-b6 | CPU | 5 | 8.9264e-10 | 7.9673e-10 | 1.1752e-09 | 8.3874e-10 | 1 | 1 | 0 | 0 | 0 | 5.9982e-05 | 8.1653e-15 | 6.7625e-06 | 0 | 0 |
| p9-scheduling-0 | dynamic-reflection | DISCOVER-b6 | CPU | 5 | 9.2884e-10 | 8.2409e-10 | 1.2197e-09 | 8.7202e-10 | 1 | 1 | 0 | 0 | 0 | 5.9982e-05 | 8.1653e-15 | 6.7625e-06 | 0 | 0 |
| p9-scheduling-0 | dynamic-reflection | DISCOVER-b6 | CUDA | 5 | 9.2884e-10 | 8.2409e-10 | 1.2197e-09 | 8.7202e-10 | 1 | 1 | 0 | 0 | 0 | 5.9982e-05 | 8.1653e-15 | 6.7625e-06 | 0 | 0 |
| p9-scheduling-0 | dynamic-reflection | RR-b6 | CPU | 5 | 8.9264e-10 | 7.9673e-10 | 1.1752e-09 | 8.3874e-10 | 1 | 1 | 0 | 0 | 0 | 5.9982e-05 | 8.1653e-15 | 6.7625e-06 | 0 | 0 |
| p9-scheduling-0 | dynamic-reflection | RR-b6 | CUDA | 5 | 8.9264e-10 | 7.9673e-10 | 1.1752e-09 | 8.3874e-10 | 1 | 1 | 0 | 0 | 0 | 5.9982e-05 | 8.1653e-15 | 6.7625e-06 | 0 | 0 |
| p9-scheduling-1 | B-300 | ADAPT-b6 | CPU | 5 | 4.9034e-04 | 3.5547e-04 | 0.001054 | 1.4438e-08 | 0.9788 | 1 | 14 | 0 | 0 | 2.0942e-04 | 4.9988e-14 | 0.03266 | 4.5776e-04 | 0 |
| p9-scheduling-1 | B-300 | ADAPT-b6 | CUDA | 5 | 4.9034e-04 | 3.5547e-04 | 0.001054 | 1.4438e-08 | 0.9788 | 1 | 14 | 0 | 0 | 2.0942e-04 | 4.9988e-14 | 0.03266 | 4.5776e-04 | 0 |
| p9-scheduling-1 | B-300 | ADAPT-no-age-b6 | CPU | 5 | 4.9034e-04 | 3.5547e-04 | 0.001054 | 1.4438e-08 | 0.9788 | 1 | 14 | 0 | 0 | 2.0942e-04 | 4.9988e-14 | 0.03266 | 4.5776e-04 | 0 |
| p9-scheduling-1 | B-300 | ADAPT-no-quality-b6 | CPU | 5 | 4.9034e-04 | 3.5547e-04 | 0.001054 | 1.4438e-08 | 0.9788 | 1 | 14 | 0 | 0 | 2.0942e-04 | 4.9988e-14 | 0.03266 | 4.5776e-04 | 0 |
| p9-scheduling-1 | B-300 | DISCOVER-b6 | CPU | 5 | 1.8556e-08 | 1.8868e-08 | 2.1982e-08 | 1.7071e-08 | 1 | 1 | 0 | 0 | 0 | 2.0942e-04 | 4.9988e-14 | 1.9352e-05 | 0 | 0 |
| p9-scheduling-1 | B-300 | DISCOVER-b6 | CUDA | 5 | 1.8556e-08 | 1.8868e-08 | 2.1982e-08 | 1.7071e-08 | 1 | 1 | 0 | 0 | 0 | 2.0942e-04 | 4.9988e-14 | 1.9352e-05 | 0 | 0 |
| p9-scheduling-1 | B-300 | RR-b6 | CPU | 5 | 2.0744e-04 | 1.7622e-04 | 3.5547e-04 | 1.4520e-08 | 0.9909 | 1 | 6 | 0 | 0 | 2.0942e-04 | 4.9988e-14 | 0.03238 | 1.9360e-04 | 0 |
| p9-scheduling-1 | B-300 | RR-b6 | CUDA | 5 | 2.0744e-04 | 1.7622e-04 | 3.5547e-04 | 1.4520e-08 | 0.9909 | 1 | 6 | 0 | 0 | 2.0942e-04 | 4.9988e-14 | 0.03238 | 1.9360e-04 | 0 |
| p9-static | B-300 | REFIT | CPU | 1 | 5.5494e-09 | 5.5494e-09 | 5.5494e-09 | 4.7431e-09 | 1 | 1 | 0 | 0 | 0 | 6.3176e-05 | 4.5197e-14 | 7.0735e-06 | 0 | 0 |
| p9-static | dynamic-free-space | REFIT | CPU | 1 | 4.7615e-09 | 4.7615e-09 | 4.7615e-09 | 4.7615e-09 | 1 | 1 | 0 | 0 | 0 | 0 | 2.4842e-15 | 4.9276e-07 | 0 | 0 |
| p9-static | dynamic-reflection | REFIT | CPU | 1 | 6.5734e-10 | 6.5734e-10 | 6.5734e-10 | 8.4887e-10 | 1 | 1 | 0 | 0 | 0 | 2.0114e-05 | 4.5917e-15 | 4.1251e-06 | 0 | 0 |

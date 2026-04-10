# Federated Privacy-Preserving Meta-Analysis

Browser-based tool for simulating federated meta-analysis with differential privacy and secure aggregation. Demonstrates the precision-privacy tradeoff in multi-site evidence synthesis.

## Features

- **Standard DerSimonian-Laird RE meta-analysis** (baseline, no privacy)
- **Differential Privacy (DP)**: Laplace mechanism with calibrated per-site noise; user-controlled epsilon privacy budget
- **Secure Aggregation**: Additive secret sharing simulation (produces identical results to standard MA)
- **Precision-Privacy Tradeoff Curve**: SE ratio across epsilon range (0.1 to 10)
- **Privacy Budget Tracker**: Circular gauge with sequential composition; warns at epsilon > 5, blocks at > 10
- **Comparison Forest Plot**: Three-method side-by-side forest with per-site original vs noisy effects
- **Secure Aggregation Demo**: Interactive share visualization per site
- **Seeded PRNG** (xoshiro128**) for deterministic, reproducible DP noise
- **Export**: CSV (all three estimates + site details) and SVG (forest plot)

## Statistical Methods

| Method | Noise Added | Result vs Standard |
|--------|-------------|-------------------|
| Standard MA | None | Baseline |
| Secure Aggregation | None (secret sharing) | Identical |
| Differentially Private | Laplace(0, sensitivity/epsilon) | Wider CIs |

- **Sensitivity**: `(Y_max - Y_min) / n_i` per site
- **Privacy budget**: Sequential composition (sum of epsilons across analyses)
- **Pooling**: DerSimonian-Laird random-effects

## Demo Data

8 US academic medical centers with simulated treatment effects (SMD scale):
Mass General, Mayo Clinic, Cleveland Clinic, Johns Hopkins, UCSF, UCLA, Duke, Stanford.

## Usage

1. Open `index.html` in any modern browser (offline, no CDN)
2. Click "Load Demo Data" or paste CSV (columns: Site, Effect, SE, N, [Epsilon])
3. Adjust global epsilon slider (0.1-10, log scale)
4. Set outcome range [Y_min, Y_max] for sensitivity calculation
5. Click "Analyze"
6. Explore tabs: Forest, Precision-Privacy Curve, Budget Gauge, Secure Agg Demo, Details

## Tests

```bash
cd C:\Models\FederatedMA
python -m pytest test_app.py -v
```

17 tests covering: correctness, determinism, privacy properties, rendering, exports.

## Author

Mahmood Ahmad, Tahir Heart Institute

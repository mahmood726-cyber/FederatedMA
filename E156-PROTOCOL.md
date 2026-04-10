# E156-PROTOCOL: Federated Privacy-Preserving Meta-Analysis

## Project
FederatedMA

## Dates
- Created: 2026-04-09
- Last updated: 2026-04-09

## E156 Body (CURRENT)
Can multi-site meta-analyses preserve patient privacy without sacrificing statistical precision? We simulated federated evidence synthesis across 8 US academic medical centers using differential privacy (Laplace mechanism) and secure aggregation on summary-level treatment effects. DerSimonian-Laird random-effects pooling was performed under three regimes: standard (no privacy), secure aggregation (additive secret sharing), and differentially private (calibrated per-site noise at user-specified epsilon). Secure aggregation produced results identical to standard meta-analysis, confirming zero information loss from secret sharing; differentially private pooling widened confidence intervals proportionally to 1/epsilon, with SE ratio approaching 1.0 as epsilon exceeded 5. Precision-privacy tradeoff curves and sequential composition budget tracking remained stable across 50 epsilon values and repeated analyses with deterministic seeding. Federated meta-analysis with moderate privacy budgets (epsilon 1-5) preserves clinically meaningful precision while protecting individual-site data contributions. Results assume honest-but-curious aggregators and summary-level statistics; extension to individual patient data and malicious adversary models remains future work.

## Dashboard
https://mahmood726-cyber.github.io/FederatedMA/

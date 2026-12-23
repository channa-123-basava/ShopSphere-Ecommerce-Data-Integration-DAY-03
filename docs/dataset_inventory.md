# Dataset inventory

All datasets are synthetic and generated deterministically with seed 20261223. Keep source files immutable.

| Raw file | Data rows (including deliberate duplicates) |
|---|---:|
| `website_orders.csv` | 41 |
| `mobile_orders.csv` | 31 |
| `customers.csv` | 26 |
| `products.csv` | 12 |
| `payments.csv` | 70 |
| `deliveries.csv` | 69 |

See `data/MANIFEST.json` for file hashes and all CSV row counts. The test scenarios are catalogued in `data/reference/known_test_scenarios.csv`.

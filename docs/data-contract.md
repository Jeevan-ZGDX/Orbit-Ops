# Conjunction Data Message (CDM) Data Contract

## 1. Schema Definition & Units

Every message ingested into ManeuverGate conforms to the following schema:

| Field | Type | Unit | Description | Validation Rule |
|---|---|---|---|---|
| `event_id` | string | - | Unique conjunction event identifier | Non-empty string |
| `cdm_id` | string | - | Message unique reference | Non-empty, unique |
| `creation_time` | datetime | UTC | Message generation timestamp | Timezone-aware UTC |
| `time_to_tca` | float | days | Time until closest approach | Finite, $\ge 0.0$ |
| `miss_distance` | float | metres | Total separation at TCA | Finite, $\ge 0.0$ |
| `relative_speed` | float | m/s | Relative velocity vector magnitude | Finite, $\ge 0.0$ |
| `risk` | float | log10 Pc | Estimated collision probability | Finite, $\le 0.0$ |
| `max_risk_estimate` | float | log10 Pc | Maximum possible collision risk | Finite |
| `mission_id` | string | - | Protected satellite reference | Non-empty |
| `c_object_type` | string | - | Chaser object classification | Non-empty (e.g. DEBRIS, PAYLOAD) |
| `c_sigma_r` | float | metres | Radial covariance uncertainty | Finite, $\ge 0.0$ |
| `c_sigma_t` | float | metres | Along-track covariance uncertainty | Finite, $\ge 0.0$ |
| `c_sigma_n` | float | metres | Cross-track covariance uncertainty | Finite, $\ge 0.0$ |

---

## 2. Provenance & Licensing

- **Dataset Source**: ESA Collision Avoidance Challenge (Kelvins platform) format.
- **Reference URL**: https://kelvins.esa.int/collision-avoidance-challenge/
- **Integrity**: Every raw dataset has its SHA-256 hash registered in `data/raw/MANIFEST.md` and stored in the `dataset_versions` database table upon ingestion.
- **Licence Terms**: Open access for scientific evaluation and non-operational decision support prototyping.

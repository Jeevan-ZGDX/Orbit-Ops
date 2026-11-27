# ADR 003: Leak-Free Decision Cutoff Feature Architecture

## Context
A major pitfall in satellite collision risk prediction competitions is data leakage: computing features using messages received right before closest approach, when the risk is already obvious. In real operations, thruster burn planning must be completed at least 2.0 days before TCA.

## Decision
We enforce a strict temporal filter:
$$\text{CDMs}_{\text{allowed}} = \{ c \in \text{CDMs}_{\text{event}} \mid c.\text{time\_to\_tca} \ge 2.0 \text{ days} \}$$
All state, trend, stability, and covariance features are derived strictly from $\text{CDMs}_{\text{allowed}}$.

## Consequences
- Zero temporal leakage.
- Enforced with automated unit tests (`test_leakage_invariance_when_post_cutoff_altered`) that radically modify post-cutoff CDMs and verify that feature outputs remain 100% invariant.

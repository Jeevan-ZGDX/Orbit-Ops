# ADR 002: Cryptographic Hash-Chained Audit Trail

## Context
Safety-critical space operations require accountability. Regulators and collision investigation boards require proof that automated decision recommendations and operator actions have not been retroactively altered or deleted.

## Decision
We implement an append-only audit log where every entry is chained to the previous entry using SHA-256:
$$\text{Hash}_i = \text{SHA-256}\left(\text{Hash}_{i-1} \parallel \text{CanonicalJSON}(\text{Payload}_i) \parallel \text{Timestamp}_i\right)$$

## Consequences
- Any post-hoc mutation of a past entry immediately breaks verification for all subsequent blocks.
- The verification algorithm is fast ($O(N)$ linear pass) and accessible via both REST API and CLI (`mg audit verify`).

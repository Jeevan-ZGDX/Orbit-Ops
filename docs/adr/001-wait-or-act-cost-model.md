# ADR 001: The Wait-or-Act Cost Decision Model

## Context
Standard conjunction risk tools output a single probability or binary threshold ("Risk > 1e-4"). However, operators do not just need to know if an event is dangerous—they must decide *when* to execute a burn under time pressure. Propellant cannot be replenished; unnecessary avoidance burns prematurely end a spacecraft's mission life.

## Decision
We implement a decision-theoretic expected cost framework that explicitly compares the expected cost of acting immediately ($\text{Cost}_{\text{ACT}}$) against holding for the next tracking update ($\text{Cost}_{\text{WAIT}}$).

## Consequences
- Operators can see the exact expected fuel saved by waiting.
- Overrides ensure flight safety is never compromised when risk is critically high ($p \ge 0.50$) or when deadlines expire prior to the next message.

"""Property-based testing with Hypothesis verifying invariants and monotonicity."""

from hypothesis import given
from hypothesis import strategies as st

from mg_core.decision import DecisionInputs, evaluate_wait_or_act


@given(
    p_now=st.floats(min_value=0.01, max_value=0.49),
    p_spike=st.floats(min_value=0.001, max_value=0.49),
    fuel_low=st.floats(min_value=0.5, max_value=5.0),
    fuel_delta=st.floats(min_value=0.1, max_value=20.0),
    satellite_val=st.floats(min_value=100.0, max_value=5000.0),
)
def test_cost_monotonicity_property(p_now, p_spike, fuel_low, fuel_delta, satellite_val):
    """Monotonicity Invariant (Section 16.2.3):
    Increasing fuel cost never shifts a recommendation from WAIT to ACT, all else equal.
    """
    fuel_high = fuel_low + fuel_delta

    base_kwargs = {
        "p_dangerous_now": p_now,
        "p_dangerous_next": p_now * 0.9,
        "p_spike_before_deadline": p_spike,
        "satellite_value": satellite_val,
        "hours_to_deadline": 24.0,
        "hours_to_next_cdm": 6.0,
        "hours_since_last_cdm": 2.0,
        "high_risk_threshold": 0.50,
    }

    res_low = evaluate_wait_or_act(DecisionInputs(fuel_cost=fuel_low, **base_kwargs))
    res_high = evaluate_wait_or_act(DecisionInputs(fuel_cost=fuel_high, **base_kwargs))

    # If already WAIT with lower fuel cost, increasing fuel cost MUST remain WAIT
    if res_low.recommendation == "WAIT":
        assert res_high.recommendation == "WAIT", (
            f"Violated monotonicity: WAIT at fuel={fuel_low} turned into {res_high.recommendation} at fuel={fuel_high}"
        )

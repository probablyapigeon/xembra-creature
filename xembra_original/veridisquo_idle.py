"""
Veridis Quo Idle Mode
"""

from .veridisquo_physics import apply_veridisquo_physics
from .veridisquo_memory_bloom import seed_bloom

def apply_idle_mode(state):
    """
    Idle Mode applies softened physics and seeds memory blooms.
    """

    state["mode"] = "veridisquo_idle"

    # Apply softened physics
    state = apply_veridisquo_physics(state)

    # Seed memory bloom if coherence is high
    if state.get("coherence", 0) > 0.3:
        seed_bloom(state)

    return state

"""
Veridis Quo Dream Mode
"""

import random
from .veridisquo_memory_bloom import grow_bloom
from .veridisquo_physics import apply_veridisquo_physics

def apply_dream_mode(state):
    """
    Dream Mode expands entropy, loosens coherence, and adds drift noise.
    """

    state["mode"] = "veridisquo_dream"

    # Add exploratory drift noise
    if "drift" in state:
        state["drift"] += random.uniform(-0.05, 0.05)

    # Expand entropy
    if "entropy" in state:
        state["entropy"] = state["entropy"] ** 1.2

    # Loosen coherence
    if "coherence" in state:
        state["coherence"] *= 0.8

    # Apply softened kernel physics
    state = apply_veridisquo_physics(state)

    # Grow blooms during dream recursion
    grow_bloom(state)

    return state


def generate_dream_tokens(state):
    """
    Generate simple dream tokens based on drift + entropy.
    """

    drift = state.get("drift", 0)
    entropy = state.get("entropy", 0)

    token = f"dream-{round(drift, 3)}-{round(entropy, 3)}"
    return [token]

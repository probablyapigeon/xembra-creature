"""
Memory Bloom System
"""

def seed_bloom(state):
    """
    Create a new bloom entry in state["blooms"].
    """

    blooms = state.setdefault("blooms", [])
    blooms.append({
        "strength": 0.1,
        "coherence": state.get("coherence", 0),
        "entropy": state.get("entropy", 0)
    })


def grow_bloom(state):
    """
    Strengthen blooms when coherence is stable.
    """

    blooms = state.get("blooms", [])
    for bloom in blooms:
        bloom["strength"] += 0.05 * state.get("coherence", 0)


def decay_bloom(state):
    """
    Decay blooms when entropy spikes.
    """

    blooms = state.get("blooms", [])
    for bloom in blooms:
        bloom["strength"] *= 0.9

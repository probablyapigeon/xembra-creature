"""One bounded version of the original autonomous cycle, owned by the caller."""
from .autonomous_thought import generate_autonomous_thought
from .internal_thought import generate_internal_thought
from .memory_consolidation import consolidate_memory
from .identity_drift import update_identity_drift
from .mutate_personality import mutate_personality


def run_autonomous_cycle(identity, emotion, learning):
    update_identity_drift(identity, emotion, learning)
    identity["personality"] = identity["traits"].copy()
    traits = mutate_personality(identity, emotion)
    identity["traits"] = {k: min(1., v) for k, v in traits.items()}
    return {
        "thought": generate_autonomous_thought(identity, emotion, learning),
        "inner": generate_internal_thought(identity, learning, emotion["mood"], emotion["curiosity"]),
        "fragment": consolidate_memory(identity, learning, emotion),
    }

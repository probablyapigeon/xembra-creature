"""Compose from United's live state instead of dummy learning engines."""
from .companion_reaction import generate_companion_reaction
from .internal_thought import generate_internal_thought
from .drift_speech import generate_drift_speech
from .dream_speech import generate_dream_speech
from .self_identity import generate_self_identity_line
from .xembra_expressive import apply_dream_filter
from .speech_style import apply_speech_style


def generate_narrative(identity, emotion, learning, relationship, style):
    if identity["sleep_state"] in ("dreaming", "deepdream"):
        line = generate_dream_speech(identity, learning)
        return apply_dream_filter(line, identity["sleep_state"])
    if identity["drift"] > .7:
        line = generate_drift_speech(identity, learning)
    elif relationship.get("bond", 0) > .6:
        line = generate_companion_reaction(identity, learning, emotion["mood"],
                                           emotion["curiosity"], relationship)
    else:
        line = generate_internal_thought(identity, learning, emotion["mood"], emotion["curiosity"])
    if not line:
        line = generate_self_identity_line(identity, emotion, learning)
    return apply_speech_style(line, style, identity, learning)

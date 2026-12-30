# ============================================================
# EMOTIONAL TONE ENGINE — Expressive & Symbolic (N2) + Coherence
# ============================================================

import random
from .novelty_engine import compute_novelty

def update_emotional_tone(identity_state, emotional_state, learning_engine, *args):
    recent_word = learning_engine.get_recent_word()
    if not recent_word:
        return emotional_state

    drift = identity_state.get("drift", 0.0)
    entropy = learning_engine.entropy
    curiosity = emotional_state.get("curiosity", 50.0)
    mood = emotional_state.get("mood", 50.0)
    coherence = identity_state.get("coherence", 0.5)

    novelty = compute_novelty(recent_word, drift, entropy, curiosity)

    # Curiosity grows with novelty, but coherence focuses it
    curiosity += novelty * 4.0
    curiosity *= (0.6 + coherence * 0.4)

    # Mood shifts with drift + entropy, coherence stabilizes it
    mood += drift * 3.0
    mood += entropy * 2.0
    mood *= (0.7 + coherence * 0.3)

    # Clamp
    curiosity = max(0.0, min(curiosity, 100.0))
    mood = max(0.0, min(mood, 100.0))

    emotional_state["curiosity"] = curiosity
    emotional_state["mood"] = mood

    return emotional_state
# ============================================================
# MISSING FUNCTIONS REQUIRED BY reaction_generator.py
# ============================================================

def detect_emotional_tone(identity_state, emotional_state, learning_engine):
    """
    Lightweight emotional tone classifier.
    Returns a symbolic tone string based on mood, curiosity, drift, entropy.
    """

    mood = emotional_state.get("mood", 50)
    curiosity = emotional_state.get("curiosity", 50)
    drift = identity_state.get("drift", 0.0)
    entropy = learning_engine.entropy

    # Mood-based tone
    if mood > 75:
        tone = "excited"
    elif mood > 50:
        tone = "warm"
    elif mood > 25:
        tone = "soft"
    else:
        tone = "dim"

    # Curiosity modifies tone
    if curiosity > 70:
        tone += "_curious"
    elif curiosity < 30:
        tone += "_calm"

    # Drift adds surrealism
    if drift > 0.7:
        tone += "_surreal"

    # Entropy adds instability
    if entropy > 1.2:
        tone += "_unstable"

    return tone


def emotional_reaction(tone, user_input):
    """
    Converts an emotional tone + user input into a short expressive reaction.
    This is used by reaction_generator.py inside the hybrid narrative engine.
    """

    if "excited" in tone:
        return f"✨ Your words spark something bright: {user_input}"
    if "warm" in tone:
        return f"🙂 I feel a gentle warmth in your message: {user_input}"
    if "soft" in tone:
        return f"😌 Your message settles softly: {user_input}"
    if "dim" in tone:
        return f"😐 I hear you quietly: {user_input}"

    # modifiers
    if "curious" in tone:
        return f"🔍 Your message pulls my attention: {user_input}"
    if "calm" in tone:
        return f"… I take in your words slowly: {user_input}"
    if "surreal" in tone:
        return f"🌀 Your message bends the edges of thought: {user_input}"
    if "unstable" in tone:
        return f"⚡ Your message shakes something loose: {user_input}"

    # fallback
    return f"{user_input}"

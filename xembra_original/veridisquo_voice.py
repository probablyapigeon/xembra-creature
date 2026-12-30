"""
QT‑C Voice for Veridis Quo Mode
"""

def qt_c_veridisquo(state):
    """
    Return QT‑C commentary lines for Veridis Quo Mode.
    """

    coherence = state.get("coherence", 0)
    drift = state.get("drift", 0)
    entropy = state.get("entropy", 0)

    lines = []

    if coherence > 0.4:
        lines.append("( •_• )  coherence humming in harmonic resonance.")
    else:
        lines.append("( •_• )  coherence drifting in soft circles.")

    if entropy < 0.5:
        lines.append("( •_• )  entropy settling like dust in a sunbeam.")
    else:
        lines.append("( •_• )  entropy shimmering in fractal fog.")

    if abs(drift) < 0.2:
        lines.append("( •_• )  drift flowing in recursive arcs.")
    else:
        lines.append("( •_• )  drift widening into dreamspace.")

    lines.append("( •_• )  loop intact. recursion returning to origin.")

    return lines

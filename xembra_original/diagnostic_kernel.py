"""
Kernel Diagnostic for Veridis Quo Mode
"""

from .veridisquo_kernel_breathing import generate_breathing_sparkline
from .veridisquo_voice import qt_c_veridisquo

def run_kernel_diagnostic(state):
    """
    Assemble sparkline, coherence meter, drift waveform,
    residual tension, QT‑C commentary, and bloom status.
    """

    eigenvalues = state.get("eigenvalues", [])
    sparkline = generate_breathing_sparkline(eigenvalues)

    coherence = state.get("coherence", 0)
    drift = state.get("drift", 0)
    entropy = state.get("entropy", 0)
    blooms = state.get("blooms", [])

    coherence_meter = f"[{'█' * int(coherence * 10)}{'.' * (10 - int(coherence * 10))}]"
    drift_waveform = "~" * max(1, int(abs(drift) * 10))
    residual = f"{round((1 - coherence)**2, 3)}"

    qt_c = qt_c_veridisquo(state)

    return {
        "sparkline": sparkline,
        "coherence_meter": coherence_meter,
        "drift_waveform": drift_waveform,
        "residual": residual,
        "qt_c": qt_c,
        "blooms": blooms
    }

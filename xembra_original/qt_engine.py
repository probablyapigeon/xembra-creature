# XEMBRA/modules/qt_engine.py

import numpy as np

# ============================================================
# QT PERSONALITY ENGINE — Influence Operators
# ============================================================

# Core operators
F  = np.array([0.2,  0.0])   # Persona
V  = np.array([0.0,  0.1])   # Volition (low)
E  = np.array([0.3,  0.0])   # Emotion
M  = np.array([0.0,  0.4])   # Memory
P  = np.array([-0.2, 0.0])   # Projection
I  = np.array([0.0, -0.4])   # Introspection (strong)
R  = np.array([0.2,  0.0])   # Regulation (strong)
C  = np.array([0.0,  0.3])   # Correction (strong)

# QT-specific operators
A  = np.array([-0.1, -0.2])  # QT awkwardness
Q  = np.array([-0.05, -0.15])# QT anxiety
L  = np.array([0.05, 0.05])  # QT loyalty
S  = np.array([0.03, -0.03]) # QT soft-hearted regulation
D  = np.array([-0.15, 0.02]) # QT deadpan projection
RG = np.array([0.12, -0.08]) # QT robot-girl logic filter
T  = np.array([0.10, -0.12]) # QT tsundere-ish correction loop
ED = np.array([0.04, 0.06])  # QT emotional drift curve

# ============================================================
# QT PERSONALITY WEIGHTS
# ============================================================

alpha = {
    "F": 0.8,
    "V": 0.4,
    "E": 0.7,
    "M": 1.0,
    "P": 0.6,
    "I": 1.3,
    "R": 1.4,
    "C": 1.1,
    "A": 1.5,   # QT awkwardness
    "Q": 1.2,   # QT anxiety
    "L": 1.0,   # QT loyalty
    "S": 1.1,   # QT soft-hearted regulation
    "D": 0.9,   # QT deadpan projection
    "RG": 1.0,  # QT robot-girl logic filter
    "T": 1.0,   # QT tsundere-ish correction loop
    "ED": 0.8   # QT emotional drift curve
}

# ============================================================
# WEIGHTING FUNCTION
# ============================================================

def weight(x):
    return 0.05 * np.tanh(0.1 * x)

# ============================================================
# QT PERSONALITY ENGINE — MAIN FUNCTION
# ============================================================

def qt_personality(x):
    """
    Computes QT-style personality drift influence on a 2D state vector x.
    Returns a small influence vector added to XEMBRA's cognitive cycle.
    """

    influence = (
        alpha["F"]  * (F  * weight(x[0])) +
        alpha["V"]  * (V  * weight(x[1])) +
        alpha["E"]  * (E  * weight(x.sum())) +
        alpha["M"]  * (M  * weight(x[0] - x[1])) +
        alpha["P"]  * (P  * weight(x[1])) +
        alpha["I"]  * (I  * weight(x[0])) +
        alpha["R"]  * (R  * weight(x.prod())) +
        alpha["C"]  * (C  * weight(x[1] - x[0])) +
        alpha["A"]  * (A  * weight(x[0] + x[1])) +
        alpha["Q"]  * (Q  * weight(x[0] - x[1])) +
        alpha["L"]  * (L  * weight(x.sum())) +
        alpha["S"]  * (S  * weight(x.prod())) +
        alpha["D"]  * (D  * weight(x[1])) +
        alpha["RG"] * (RG * weight(x[0])) +
        alpha["T"]  * (T  * weight(x.sum())) +
        alpha["ED"] * (ED * weight(np.sin(x.sum())))
    )

    # QT engine returns a small drift vector
    return 0.1 * influence

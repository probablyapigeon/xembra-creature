# XEMBRA/modules/cognitive_cycle.py

import numpy as np

# ============================================================
# PERCEPTION MODULE
# ============================================================

def perceive():
    """
    Generates a small external perturbation vector.
    Represents environmental input into XEMBRA's cognitive cycle.
    """
    return np.random.uniform(-0.05, 0.05, size=2)


# ============================================================
# MEMORY UPDATE MODULE
# ============================================================

def update_memory(memory, x, perception):
    """
    Updates memory using a decay + reinforcement model.
    Memory slowly forgets old state and incorporates new state + perception.
    """
    return 0.9 * memory + 0.1 * (x + perception)


# ============================================================
# VOLITION ENGINE
# ============================================================

def volition(x, memory):
    """
    Computes XEMBRA's intent drift.
    Volition is influenced by identity (x) and memory.
    """
    return 0.1 * np.array([
        0.2 * x[0] + 0.1 * memory[0],
        0.1 * x[1] + 0.2 * memory[1]
    ])


# ============================================================
# FULL XEMBRA COGNITIVE CYCLE
# ============================================================

def xembra_cycle(x, memory, qt_personality, beta, X, CU, ST, weight):
    """
    Executes one full cognitive cycle step for XEMBRA.
    Combines:
      - perception
      - QT personality drift
      - volition (intent)
      - XEMBRA outer influences
      - memory update
    """

    # 1. Perception
    p = perceive()

    # 2. QT personality drift
    qt = qt_personality(x)

    # 3. Volition (intent)
    v = volition(x, memory)

    # 4. XEMBRA outer influences
    xembra_influence = (
        beta["X"] * (X * weight(x.sum())) +
        beta["CU"] * (CU * weight(x[0])) +
        beta["ST"] * (ST * weight(x[1]))
    )

    # 5. Combine everything
    new_x = x + qt + v + xembra_influence + p

    # 6. Update memory
    new_memory = update_memory(memory, new_x, p)

    return new_x, new_memory

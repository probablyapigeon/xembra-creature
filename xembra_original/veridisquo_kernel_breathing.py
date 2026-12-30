"""
Kernel Breathing Animation
"""

def generate_breathing_sparkline(eigenvalues):
    """
    Convert eigenvalues into a breathing sparkline.
    """

    if not eigenvalues:
        return "..."

    # Normalize eigenvalues to 0–1
    mn = min(eigenvalues)
    mx = max(eigenvalues)
    span = mx - mn if mx != mn else 1

    normalized = [(v - mn) / span for v in eigenvalues]

    chars = "▁▂▃▄▅▆▇█"
    spark = "".join(chars[int(n * (len(chars) - 1))] for n in normalized)

    return spark

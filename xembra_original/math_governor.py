# ============================================================
# MATH GOVERNOR
# ============================================================

import re

class MathGovernor:

    def __init__(self):
        # Matches simple math expressions
        self.math_pattern = r"^[0-9\+\-\*/\(\)=\s]+$"

    def is_math(self, text):
        return bool(re.match(self.math_pattern, text))

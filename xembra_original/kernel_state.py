# ============================================================
# KERNEL STATE — Real Mathematical Engine (Phase 1, patched)
# ============================================================
import numpy as np

class KernelState:
    def __init__(self, d=8, alpha=0.9, eps=1e-3):
        """
        - h_t: recurrent state vector in R^d
        - g_t: gradient vector in R^d
        - W_g: projection matrix (d x d) -- identity placeholder until
               g_t comes from a real backward pass instead of heuristic
               scalars (see update_gradient)
        - K_t: PSD kernel matrix (d x d), now updated as an EMA so Tr_t
               and the eigenvalues stay bounded instead of growing
               forever under a steady input
        """
        self.d = d
        self.alpha = alpha
        self.eps = eps
        self.g_t = np.zeros(d)
        self.W_g = np.eye(d)
        self.h_t = np.zeros(d)
        A = np.random.randn(d, d)
        self.K_t = A.T @ A

    def update_gradient(self, drift, entropy, curiosity, mood):
        """
        PHASE 1 PLACEHOLDER: builds g_t from heuristic scalars, not a
        real gradient yet. Note g_t[2] (curiosity/100.0) and g_t[5]
        (curiosity*0.01) are always identical -- worth pruning once
        real gradient dimensions replace some of these.
        """
        self.g_t = np.array([
            drift,
            entropy,
            curiosity / 100.0,
            mood / 100.0,
            drift * entropy,
            curiosity * 0.01,
            np.sin(drift),
            np.cos(entropy)
        ])[:self.d]

    def update_h_t(self):
        self.h_t = self.W_g @ self.g_t

    def update_kernel(self):
        """
        FIXED: was `K_t = K_t + outer(h_t, h_t)` -- pure accumulation,
        no decay. Confirmed this made lambda_max grow by exactly
        ||h_t||^2 every step, forever, under a constant h_t (verified
        against a live run: converged to ||h||^2 = 2.17328/step over
        100-100000-step blocks, independent of the random K_0 seed).

        Now a proper EMA: old contributions get discounted by alpha
        each step, so K_t (and Tr_t, and the eigenvalues) converge to
        a fixed point under a constant input instead of diverging.
        """
        K_hat = (np.outer(self.h_t, self.h_t)
                 + self.eps * (self.h_t @ self.h_t) * np.eye(self.d))
        self.K_t = self.alpha * self.K_t + (1 - self.alpha) * K_hat

    def rayleigh_quotient(self):
        """
        FIXED: was returning the raw quadratic form h_t^T K_t h_t with
        no normalization -- not actually a Rayleigh quotient (and not
        scale-invariant: scaling h_t by 10 would 100x this number for
        no meaningful reason). Now divides by ||h_t||^2, so the result
        is bounded between K_t's min and max eigenvalues, as a real
        Rayleigh quotient must be.
        """
        denom = self.h_t @ self.h_t
        if denom <= 0:
            return 0.0
        return float(self.h_t.T @ self.K_t @ self.h_t) / denom

    def eigenvalues(self):
        return np.linalg.eigvalsh(self.K_t)

    def norm(self):
        return np.linalg.norm(self.h_t)

    def step(self, drift, entropy, curiosity, mood):
        self.update_gradient(drift, entropy, curiosity, mood)
        self.update_h_t()
        self.update_kernel()
        return {
            "h_t": self.h_t.copy(),
            "rq": self.rayleigh_quotient(),
            "eigenvalues": self.eigenvalues().copy(),
            "norm": self.norm(),
        }


if __name__ == "__main__":
    # Smoke test: a constant input should now CONVERGE, not diverge.
    ks = KernelState(d=8)
    checkpoints = {0, 100, 1000, 5000, 19999}
    for i in range(20000):
        r = ks.step(drift=0.4, entropy=0.1, curiosity=50, mood=60)
        if i in checkpoints:
            print(f"step {i:>6d}  lambda_max={r['eigenvalues'][-1]:.4f}  "
                  f"rq={r['rq']:.4f}")
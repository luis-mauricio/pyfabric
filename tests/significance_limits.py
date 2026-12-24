"""Simulate the limits used by the significance test (pyfabric/fabric_shape.py).

Usage: python tests/significance_limits.py [samples]

Random directions are drawn many times for each number of data. The limits are
the ratios of the largest to the smallest eigenvalue exceeded by chance in 10,
5 and 1% of the samples, as Woodcock and Naylor (1983) did.
"""

import sys

import numpy as np

SIZES = (5, 6, 7, 8, 9, 10, 12, 15, 20, 30, 50, 100, 200, 500, 1000)


def simulate(n, samples, seed=2026):
    """Limits of the ratio for 90, 95 and 99% confidence."""
    rng = np.random.default_rng([seed, n])
    ratios, block = [], max(1, 500_000 // n)
    for start in range(0, samples, block):
        v = rng.normal(size=(min(block, samples - start), n, 3))
        v /= np.linalg.norm(v, axis=2, keepdims=True)
        values = np.linalg.eigvalsh(v.transpose(0, 2, 1) @ v)
        ratios.append(values[:, 2] / values[:, 0])
    return np.percentile(np.concatenate(ratios), [90, 95, 99])


if __name__ == "__main__":
    samples = int(sys.argv[1]) if len(sys.argv) > 1 else 200_000
    for n in SIZES:
        print(f"    {n}: ({', '.join(f'{x:.3f}' for x in simulate(n, samples))}),", flush=True)

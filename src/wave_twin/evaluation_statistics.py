"""Run-level descriptive/paired statistics; frames are never independent replicates."""

import numpy as np


def describe(values):
    valid = [float(x) for x in values if x is not None and np.isfinite(x)]
    n = len(valid)
    result = dict(n=n, excluded=len(values) - n, unit="independent declared scenario/run")
    if not n:
        return {**result, "unavailable_reason": "No finite defined observations"}
    a = np.asarray(valid)
    return {
        **result,
        "mean": float(a.mean()),
        "median": float(np.median(a)),
        "sd": float(a.std(ddof=1)) if n > 1 else None,
        "iqr": float(np.percentile(a, 75) - np.percentile(a, 25)),
        "min": float(a.min()),
        "max": float(a.max()),
        "empirical_p95": float(np.percentile(a, 95)),
        "tail_caution": "Descriptive order statistic; not a reliable tail estimate"
        if n < 20
        else None,
    }


def energy_ratio(numerator, denominator):
    if not np.isfinite(numerator) or not np.isfinite(denominator):
        raise ValueError("Nonfinite energy")
    if numerator < 0 or denominator < 0:
        raise ValueError("Negative energy")
    return (
        {"value": numerator / denominator, "unavailable_reason": None}
        if denominator
        else {"value": None, "unavailable_reason": "Zero reference energy"}
    )


def paired_ratios(reference, method, *, seed=901, repetitions=4000):
    """Paired geometric-mean speedup, resampling complete matched pairs."""
    if len(reference) != len(method):
        raise ValueError("Unmatched replicate populations")
    ratios = [
        a / b
        if a is not None and b is not None and np.isfinite(a) and np.isfinite(b) and a > 0 and b > 0
        else None
        for a, b in zip(reference, method, strict=True)
    ]
    summary = describe(ratios)
    valid = np.asarray([x for x in ratios if x is not None])
    summary.update(
        ratios=ratios,
        bootstrap_seed=seed,
        bootstrap_repetitions=repetitions,
        ci95=None,
        ci_reason="Fewer than five defined independent pairs",
    )
    if len(valid):
        logs = np.log(valid)
        summary["geometric_mean"] = float(np.exp(logs.mean()))
        if len(valid) >= 5:
            rng = np.random.default_rng(seed)
            estimates = np.exp(rng.choice(logs, size=(repetitions, len(logs))).mean(axis=1))
            summary.update(ci95=np.percentile(estimates, [2.5, 97.5]).tolist(), ci_reason=None)
    return summary


def pareto(points):
    """Indices nondominated in (cost,error), excluding explicitly undefined coordinates."""
    valid = [
        (i, float(x), float(y))
        for i, (x, y) in enumerate(points)
        if x is not None and y is not None and np.isfinite(x) and np.isfinite(y)
    ]
    return [
        i
        for i, x, y in valid
        if not any(a <= x and b <= y and (a < x or b < y) for _, a, b in valid)
    ]

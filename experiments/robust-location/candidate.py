"""A small illustrative robust estimator, not a novel algorithm."""
from statistics import mean, median


def estimate(samples):
    center = median(samples)
    mad = median(abs(x - center) for x in samples)
    # Gaussian-consistent scale; clipped data preserve efficiency on clean cases.
    limit = 3.0 * 1.4826 * mad
    return mean(max(center - limit, min(center + limit, x)) for x in samples)

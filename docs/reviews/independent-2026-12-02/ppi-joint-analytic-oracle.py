"""Independent PPI++ §4 Cor. 3 controls, defined before opening implementation."""
from fractions import Fraction
from math import log, sqrt
from statistics import NormalDist

CONFIDENCE = Fraction(9, 10)
GROUPS = ((1, 2, 6), (0, 4, 8))
SINGULAR_GROUPS = (GROUPS[0], (4, 4, 4))
CHI2_2 = -2 * log(1 - CONFIDENCE)  # survival function is exp(-x/2) for 2 df
BONFERRONI_Z = NormalDist().inv_cdf(1 - float((1 - CONFIDENCE) / 4))

def derive(groups):
    group_means = [Fraction(sum(group), len(group)) for group in groups]
    va, vb = [sum((y - mean)**2 for y in group) / len(group)**2
              for group, mean in zip(groups, group_means)]
    # Two independent group intercepts with empirical moment variance divided
    # by group size. The intercept/slope is (mean_a, mean_b - mean_a).
    center = (group_means[0], group_means[1] - group_means[0])
    covariance = ((va, -va), (-va, va + vb))
    rectangle = [(float(m) - BONFERRONI_Z * sqrt(v), float(m) + BONFERRONI_Z * sqrt(v))
                 for m, v in zip(center, (va, va + vb))]
    precision = (((1/va + 1/vb), 1/vb), (1/vb, 1/vb)) if va and vb else None
    return center, covariance, rectangle, precision

def geometry(distance):
    intercept, slope = distance
    return float(Fraction(9,14)*intercept**2 + Fraction(9,32)*(intercept+slope)**2)

assert derive(GROUPS)[0] == (3, 1)
assert derive(GROUPS)[1] == ((Fraction(14,9), -Fraction(14,9)),
                             (-Fraction(14,9), Fraction(46,9)))
assert geometry((2,-2)) < CHI2_2 < geometry((2,2))
assert derive(SINGULAR_GROUPS)[3] is None

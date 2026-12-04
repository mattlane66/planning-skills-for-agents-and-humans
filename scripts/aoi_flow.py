"""Deterministic scheduling and queue mechanisms for the synthetic AOI controller."""

from fractions import Fraction
from functools import cache

def minimum_delay_cost(jobs, dependencies):
    """Return minimum cost and order for (hours, dollars/hour) integer jobs.

    Each dependency is (predecessor index, successor index). All jobs are
    available at time zero and one verifier processes them without interruption.
    The 12-job limit bounds reference computation, regardless of dollar inputs.
    """
    count = len(jobs)
    if count > 12:
        raise ValueError("reference model supports at most 12 jobs")
    for hours, rate in jobs:
        if type(hours) is not int or type(rate) is not int or hours <= 0 or rate < 0:
            raise ValueError("use positive integer hours and nonnegative integer rates")

    prerequisites = [0] * count
    for predecessor, successor in dependencies:
        endpoints = (predecessor, successor)
        if any(type(index) is not int or not 0 <= index < count for index in endpoints):
            raise ValueError("dependency refers to an unknown job")
        prerequisites[successor] |= 1 << predecessor

    @cache
    def solve(remaining):
        if remaining == 0:
            return 0, ()

        unfinished = [index for index in range(count) if remaining & (1 << index)]
        ready = [index for index in unfinished if not (remaining & prerequisites[index])]
        if not ready:
            raise ValueError("dependencies contain a cycle")

        delay_rate = sum(jobs[index][1] for index in unfinished)
        options = []
        for index in ready:
            next_cost, next_order = solve(remaining ^ (1 << index))
            options.append((jobs[index][0] * delay_rate + next_cost, (index,) + next_order))
        return min(options)

    return solve((1 << count) - 1)


def waiting_times(arrivals, services):
    """Return waits in input order for a nonpreemptive FIFO queue, initially empty."""
    arrivals = tuple(arrivals)
    services = tuple(services)
    if len(arrivals) != len(services):
        raise ValueError("each arrival requires one service duration")
    if any(type(time) is not int or time < 0 for time in arrivals) or any(
        left > right for left, right in zip(arrivals, arrivals[1:])
    ):
        raise ValueError("arrival times must be nondecreasing nonnegative integers")
    if any(type(duration) is not int or duration <= 0 for duration in services):
        raise ValueError("service durations must be positive integers")

    waits = [0] if arrivals else []
    for index, next_arrival in enumerate(arrivals[1:]):
        interval = next_arrival - arrivals[index]
        waits.append(max(0, waits[-1] + services[index] - interval))
    return tuple(waits)


def sample_information_value(prior, likelihood, payoffs):
    """Return gross EVSI for explicit finite probability weights and dollar payoffs."""
    def probabilities(weights):
        if not isinstance(weights, list) or not 1 <= len(weights) <= 16 or any(
            type(weight) is not int or weight < 0 for weight in weights
        ) or sum(weights) == 0:
            raise ValueError("probability weights need 1–16 nonnegative integers and positive total")
        total = sum(weights)
        return [Fraction(weight, total) for weight in weights]

    prior = probabilities(prior)
    if not isinstance(likelihood, list) or len(likelihood) != len(prior):
        raise ValueError("likelihood needs a probability row for each state")
    conditional = [probabilities(row) for row in likelihood]
    signals = len(conditional[0])
    if any(len(row) != signals for row in conditional):
        raise ValueError("likelihood rows must name the same signals")
    if not isinstance(payoffs, list) or not 1 <= len(payoffs) <= 16 or any(
        not isinstance(row, list) or len(row) != len(prior) or any(type(payoff) is not int for payoff in row)
        for row in payoffs
    ):
        raise ValueError("payoffs need 1–16 actions with one integer dollar amount per state")

    baseline = max(sum(p * payoff for p, payoff in zip(prior, action)) for action in payoffs)
    informed = sum(
        max(sum(p * row[signal] * payoff for p, row, payoff in zip(prior, conditional, action))
            for action in payoffs)
        for signal in range(signals)
    )
    return informed - baseline

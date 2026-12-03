"""Check a bounded single-verifier scheduling model for AOI-003 and AOI-010."""

from functools import cache
from itertools import combinations, permutations, product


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


def exhaustive_schedule(jobs, dependencies):
    """Independent calculation by feasible permutations and completion times."""
    options = []
    for order in permutations(range(len(jobs))):
        positions = {index: position for position, index in enumerate(order)}
        if any(positions[before] > positions[after] for before, after in dependencies):
            continue
        completion_time = 0
        cost = 0
        for index in order:
            hours, rate = jobs[index]
            completion_time += hours
            cost += completion_time * rate
        options.append((cost, order))
    return min(options)


def check_reference():
    job_sets = (
        ((4, 2), (1, 5), (2, 3), (3, 0)),
        ((2, 1), (1, 20), (3, 5), (2, 8)),
        ((5, 0), (1, 0), (2, 0), (1, 0)),
    )
    graphs = set()
    for order in permutations(range(4)):
        possible_edges = tuple(combinations(order, 2))
        for selected in product((False, True), repeat=len(possible_edges)):
            dependencies = tuple(sorted(edge for edge, keep in zip(possible_edges, selected) if keep))
            graphs.add(dependencies)
    assert len(graphs) == 543

    cases = 0
    for dependencies, jobs in product(sorted(graphs), job_sets):
        actual = minimum_delay_cost(jobs, dependencies)
        expected = exhaustive_schedule(jobs, dependencies)
        assert actual == expected, (jobs, dependencies, expected, actual)
        cases += 1

    known_cases = (
        ((), (), (0, ())),
        (((4, 2), (1, 5), (2, 3)), (), (28, (1, 2, 0))),
        (((2, 1), (1, 20), (3, 5)), ((0, 1),), (92, (0, 1, 2))),
        (((2, 1), (1, 20), (3, 5)), (), (46, (1, 2, 0))),
        (((1, 1),) * 12, (), (78, tuple(range(12)))),
        (((10**30, 10**30),), (), (10**60, (0,))),
    )
    for jobs, dependencies, expected in known_cases:
        assert minimum_delay_cost(jobs, dependencies) == expected, (jobs, dependencies, expected)

    invalid_cases = (
        (((0, 1),), (), "positive integer hours"),
        (((1, -1),), (), "nonnegative integer rates"),
        (((True, 1),), (), "positive integer hours"),
        (((1, 1),), ((-1, 0),), "unknown job"),
        (((1, 1),), ((0, 1),), "unknown job"),
        (((1, 1),), ((0, 0),), "cycle"),
        (((1, 1), (1, 1)), ((0, 1), (1, 0)), "cycle"),
        (((1, 1),) * 13, (), "at most 12 jobs"),
    )
    for jobs, dependencies, expected in invalid_cases:
        try:
            minimum_delay_cost(jobs, dependencies)
        except ValueError as error:
            assert expected in str(error), error
        else:
            raise AssertionError((jobs, dependencies, expected))

    print(f"{cases} oracle comparisons, {len(known_cases)} known cases, {len(invalid_cases)} invalid cases passed")


if __name__ == "__main__":
    check_reference()

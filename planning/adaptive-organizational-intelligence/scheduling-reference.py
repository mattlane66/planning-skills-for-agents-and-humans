"""Check a bounded single-verifier scheduling model for AOI-003 and AOI-010."""

from itertools import combinations, permutations, product


from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from aoi_flow import minimum_delay_cost


def exhaustive_schedule(jobs, dependencies):
    """Independent calculation by feasible permutations and completion times."""
    dependencies = tuple(dependencies)
    options = []
    for order in permutations(range(len(jobs))):
        positions = {index: position for position, index in enumerate(order)}
        if any(positions[before] >= positions[after] for before, after in dependencies):
            continue
        completion_time = 0
        cost = 0
        for index in order:
            hours, rate = jobs[index]
            completion_time += hours
            cost += completion_time * rate
        options.append((cost, order))
    if not options:
        raise ValueError("dependencies contain a cycle")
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
        if len(jobs) < 12:
            assert exhaustive_schedule(jobs, iter(dependencies)) == expected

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
        checks = (minimum_delay_cost, exhaustive_schedule) if expected == "cycle" else (minimum_delay_cost,)
        for check in checks:
            try:
                check(jobs, dependencies)
            except ValueError as error:
                assert expected in str(error), error
            else:
                raise AssertionError((check.__name__, jobs, dependencies, expected))

    print(f"{cases} oracle comparisons, {len(known_cases)} known cases, {len(invalid_cases)} invalid cases passed")


if __name__ == "__main__":
    check_reference()

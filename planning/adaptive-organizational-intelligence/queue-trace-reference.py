"""Check finite single-server waits without steady-state assumptions."""

from fractions import Fraction
from itertools import accumulate, product


from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from aoi_flow import waiting_times


def event_waits(arrivals, services):
    """Count waits by emitting explicit service start and finish times."""
    last_finish = 0
    waits = []
    for arrival, duration in zip(arrivals, services):
        start = max(arrival, last_finish)
        waits.append(start - arrival)
        last_finish = start + duration
    return tuple(waits)


def check_reference():
    cases = 0
    for gaps in product((0, 1, 3), repeat=4):
        arrivals = tuple(accumulate((0, *gaps)))
        for services in product((1, 2, 4), repeat=5):
            actual = waiting_times(arrivals, services)
            assert actual == event_waits(arrivals, services), (arrivals, services, actual)
            cases += 1

    assert waiting_times((), ()) == ()
    services = (1, 1, 1, 1)
    even = waiting_times((0, 2, 4, 6), services)
    burst = waiting_times((0, 0, 4, 4), services)
    assert even == (0, 0, 0, 0)
    assert burst == (0, 1, 0, 1)
    print(f"{cases} oracle comparisons passed")
    print(f"At busy fraction 1/2, even mean wait={Fraction(sum(even), 4)} h, burst mean wait={Fraction(sum(burst), 4)} h")


if __name__ == "__main__":
    check_reference()

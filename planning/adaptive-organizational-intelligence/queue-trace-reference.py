"""Check finite single-server waits without steady-state assumptions."""

from fractions import Fraction
from itertools import accumulate, product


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

"""Lab 8 (step 14): autoscaling GPU model servers. A GPU replica takes minutes to start, so you scale on
the queue, keep some replicas warm, and find the smallest warm pool that still meets the latency SLO."""

import math


def desired_replicas(queue: float, per_replica: float, minimum: int, maximum: int) -> int:
    """ceil(queue / per_replica), kept between minimum and maximum (what KEDA does with a queue metric).
    Example: desired_replicas(10, 4, 1, 8) -> 3"""
    return max(minimum, min(maximum, math.ceil(queue / per_replica - 1e-9)))


def simulate(arrivals: list, capacity: float, start: int, cold_start: int, per_replica: float,
             minimum: int, maximum: int) -> tuple:
    """Step through time. Each step: add arrivals to the queue; ready replicas serve up to `capacity`
    requests each; then compute desired_replicas from the queue left and start new replicas, which
    become ready `cold_start` steps later; extra ready replicas above desired stop at once.
    Return (largest queue after serving, replica_steps), where replica_steps adds up ready plus starting
    replicas in every step (you pay for a GPU while it starts).
    Example: simulate([0, 0], 10, 1, 2, 4, 1, 3) -> (0, 2)"""
    queue, ready, starting, worst, paid = 0.0, start, [], 0.0, 0
    for step, arriving in enumerate(arrivals):
        ready += sum(1 for t in starting if t == step)
        starting = [t for t in starting if t > step]
        queue += arriving
        queue -= min(queue, ready * capacity)
        worst = max(worst, queue)
        want = desired_replicas(queue, per_replica, minimum, maximum)
        if want > ready + len(starting):
            starting += [step + cold_start] * (want - ready - len(starting))
        elif want < ready:
            ready = want
        paid += ready + len(starting)
    return (worst, paid)


def min_warm_for_slo(arrivals: list, capacity: float, cold_start: int, per_replica: float,
                     maximum: int, slo_queue: float) -> int:
    """Smallest minimum (and starting) replica count, from 1 to maximum, whose largest queue is at most
    slo_queue. Return -1 when even maximum is not enough.
    Example: min_warm_for_slo([5, 5], 10, 2, 4, 3, 0) -> 1"""
    for warm in range(1, maximum + 1):
        worst, _ = simulate(arrivals, capacity, warm, cold_start, per_replica, warm, maximum)
        if worst <= slo_queue:
            return warm
    return -1


def gpu_cost(replica_steps: int, step_minutes: float, dollars_per_hour: float) -> float:
    """Dollars for replica_steps of GPU time.
    Example: gpu_cost(120, 1, 2.0) -> 4.0"""
    return replica_steps * step_minutes / 60 * dollars_per_hour

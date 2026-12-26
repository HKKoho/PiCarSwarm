#!/usr/bin/env python3
"""
Runnable, no-hardware demo of PiCarSwarm's coordination concept.

Same philosophy as rai1j's SimDriver: "a pretend robot in a pretend
room. Use it first, always." Two pretend cars, pretend distance
readings that change over time, run through all three strategies so
you can see how the coordinator's decisions change -- and, just as
importantly, see the local safety layer occasionally overriding the
coordinator's suggestion when a car's own sensor disagrees.

Usage: python3 sim/demo.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from car_agent.car_agent import CarAgent
from coordinator.coordinator import Coordinator, RACE, FORMATION, SPLIT


class SimCarDriver:
    """A pretend car: front_mm is just a scripted sequence, and drive()
    only prints/logs -- no real motors anywhere in this draft.

    read_distance() returns the CURRENT value every time it's called,
    same as a real sensor would if read twice in quick succession
    (the coordinator reads it once for team status, the car reads it
    again for its own safety check -- both should see the same world).
    Call step() once per simulated tick to actually advance time."""

    def __init__(self, car_id, front_mm_sequence):
        self.car_id = car_id
        self._sequence = list(front_mm_sequence)
        self._i = 0

    def read_distance(self):
        return self._sequence[self._i % len(self._sequence)]

    def step(self):
        self._i += 1

    def drive(self, role):
        return f"(sim) motors would run for role={role}"


def run_scenario(title, strategy, sequences, ticks):
    print("=" * 70)
    print(title)
    print("=" * 70)
    coord = Coordinator()
    drivers = {}
    for car_id, seq in sequences.items():
        drivers[car_id] = SimCarDriver(car_id, seq)
        coord.add_car(CarAgent(car_id, driver=drivers[car_id]))

    for tick in range(ticks):
        print(f"\n-- tick {tick} --")
        for line in coord.tick(strategy):
            print(" ", line)
        for driver in drivers.values():
            driver.step()  # time only advances once per tick, after everyone's read it


def main():
    # Car A: starts clear, then hits something close, then clears again.
    # Car B: starts blocked, then opens up wide -- so RACE should swap
    # who's "in the lead" partway through.
    run_scenario(
        "Strategy: RACE -- clearest path leads, the other yields", RACE,
        {"car-A": [900, 700, 500, 120, 90, 400, 800],
         "car-B": [80, 100, 300, 600, 950, 950, 950]},
        ticks=7,
    )

    print()
    run_scenario(
        "Strategy: FORMATION -- both cars get the same directive", FORMATION,
        {"car-A": [900, 700, 500, 120, 90, 400, 800],
         "car-B": [80, 100, 300, 600, 950, 950, 950]},
        ticks=3,
    )
    print("\n  Notice: 'formation' isn't in car_agent's safety-checked role")
    print("  list for distance refusal in this draft -- a good exercise is")
    print("  to extend safety_check() so FORMATION respects clearance too.")

    print()
    run_scenario(
        "Strategy: SPLIT -- no team coordination, each car on its own", SPLIT,
        {"car-A": [900, 120], "car-B": [80, 950]},
        ticks=2,
    )


if __name__ == "__main__":
    main()

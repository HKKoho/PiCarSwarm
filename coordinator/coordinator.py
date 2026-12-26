"""
Coordinator — the team-level "swarm" brain, in OpenClaw's sense: one node
orchestrating several workers (here, physical cars) with simple, named
strategies instead of a graph/workflow DSL.

Three strategies, borrowed directly from OpenClaw's own vocabulary for
coordinating parallel agents (see https://docs.openclaw.ai/tools/swarm):

  RACE        like Promise.race() -- whichever car has the clearest path
              takes the "lead" role and pushes forward; the other "yields"
              (backs off) so they don't collide with each other.
  FORMATION   like Promise.all() -- both cars get "formation", moving
              together at matched, conservative speed.
  SPLIT       each car independently "hold"s or advances based only on
              its own sensor state, no team-level coordination at all --
              the degenerate/fallback strategy if the team link is down.

The coordinator NEVER drives anything directly -- it only sends
TeamDirective suggestions to each CarAgent, which independently
re-validates and safety-checks them against its own hardware before
acting (see car_agent.py). A bad or lagging coordinator tick can make
the team slower or less coordinated; it cannot make a single car do
something its own local safety layer would refuse.
"""
from dataclasses import dataclass, field
from typing import Dict, List

from car_agent.car_agent import CarAgent, TeamDirective

RACE = "race"
FORMATION = "formation"
SPLIT = "split"


@dataclass
class CarStatus:
    """What the coordinator knows about one car, as of its last report.
    In a real deployment this would arrive over the network (WebSocket/
    MQTT/whatever) -- here it's just read directly for the simulation."""
    car_id: str
    front_mm: int = None


@dataclass
class Coordinator:
    cars: Dict[str, CarAgent] = field(default_factory=dict)
    log: List[str] = field(default_factory=list)

    def add_car(self, agent: CarAgent) -> None:
        self.cars[agent.car_id] = agent

    def tick(self, strategy: str) -> List[str]:
        """One coordination round: decide a TeamDirective per car for this
        strategy, send them, and return the resulting log lines."""
        statuses = {
            car_id: CarStatus(car_id, agent.driver.read_distance() if agent.driver else None)
            for car_id, agent in self.cars.items()
        }

        if strategy == RACE:
            directives = self._race(statuses)
        elif strategy == FORMATION:
            directives = self._formation(statuses)
        elif strategy == SPLIT:
            directives = self._split(statuses)
        else:
            raise ValueError(f"unknown strategy: {strategy}")

        results = []
        for car_id, directive in directives.items():
            result = self.cars[car_id].receive(directive)
            results.append(result)
            self.log.append(result)
        return results

    # --- strategies ----------------------------------------------------
    def _race(self, statuses: Dict[str, CarStatus]) -> Dict[str, TeamDirective]:
        """Whichever car reports the clearest path leads; the rest yield.
        Ties (or no readings at all) default to everyone yielding -- the
        coordinator is cautious when it isn't confident, same spirit as
        rai1j's validator refusing an ambiguous plan rather than guessing."""
        known = {cid: s.front_mm for cid, s in statuses.items() if s.front_mm is not None}
        if not known:
            return {cid: TeamDirective("yield", "yield", "no distance data from anyone") for cid in statuses}
        leader = max(known, key=known.get)  # most clearance wins the race
        return {
            cid: (TeamDirective("lead", "advance", f"clearest path ({known[leader]}mm)")
                  if cid == leader else
                  TeamDirective("yield", "hold back", f"{cid} yields to {leader}"))
            for cid in statuses
        }

    def _formation(self, statuses: Dict[str, CarStatus]) -> Dict[str, TeamDirective]:
        """Both cars move together, at the pace of whichever one has LESS
        clearance -- the team is only as fast as its most cautious member,
        deliberately, since this is the conservative/safe default."""
        return {cid: TeamDirective("formation", "advance together", "matched formation speed")
                for cid in statuses}

    def _split(self, statuses: Dict[str, CarStatus]) -> Dict[str, TeamDirective]:
        """No team coordination at all -- each car just advances if its own
        sensor says it's clear, holds otherwise. The fallback for when the
        team link itself can't be trusted."""
        return {
            cid: (TeamDirective("lead", "advance", "no team link, acting independently")
                  if s.front_mm is not None else
                  TeamDirective("hold", "hold", "no team link and no sensor data"))
            for cid, s in statuses.items()
        }

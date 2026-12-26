"""
The ONLY bridge between an OpenClaw agent and this project's coordination
logic. See docs/orchestration.md for why OpenClaw (not Clawix) and why the
boundary here is drawn exactly this narrow.

An OpenClaw agent gets exactly one capability: suggest a strategy name.
It cannot call CarAgent.receive() directly, cannot touch a driver, and
cannot see or override validate()/safety_check() -- those stay pure
Python, run locally on each car, and never import this module at all.

Intended to be registered as an OpenClaw tool once there's a real OpenClaw
instance to register it against (see docs/orchestration.md's install
section) -- the registration mechanics depend on the installed OpenClaw
version, so they're deliberately not hardcoded here.
"""
from coordinator.coordinator import Coordinator, RACE, FORMATION, SPLIT

_KNOWN_STRATEGIES = {"race": RACE, "formation": FORMATION, "split": SPLIT}


def suggest_strategy(coordinator: Coordinator, strategy: str, reason: str = "") -> list:
    """What an OpenClaw agent calls. `strategy` must be one of "race",
    "formation", "split" -- anything else is refused here, before it ever
    reaches the coordinator, same "don't trust the caller" discipline as
    car_agent.validate() applies one layer down.

    Returns the same per-car result lines Coordinator.tick() already
    returns, so a human (or the OpenClaw agent itself, for commentary)
    can see exactly what each car actually did -- which may differ from
    what was suggested, if a car's own safety check overruled it.
    """
    if strategy not in _KNOWN_STRATEGIES:
        return [f"[orchestration] refused: unknown strategy '{strategy}'" +
                (f" ({reason})" if reason else "")]
    return coordinator.tick(_KNOWN_STRATEGIES[strategy])

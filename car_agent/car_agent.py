"""
CarAgent — runs ON each individual Pi car.

Same discipline as robot-ai-one-junior's rai1j: an AI's (or here, a
teammate's) output never reaches the hardware directly. A TeamDirective
from the coordinator is a SUGGESTION, not a command -- it still has to
pass this car's own local validator and safety check before anything
drives. A coordinator that's confused, lagging, or lying can't make a
car do something genuinely unsafe; it can only make it do something
genuinely unhelpful (which a human or a later coordinator tick can
correct). That asymmetry is the whole point.

    coordinator ──TeamDirective (suggestion)──►  CarAgent
                                                      │
                                                      ▼
                                          validate(): is this move legal
                                          for THIS car's own hardware?
                                                      │
                                                      ▼
                                          safety_check(): are THIS car's
                                          own sensors (distance, etc.)
                                          actually okay with it, right now?
                                                      │
                                                      ▼ (only if both pass)
                                                   drive()

This module has no networking in it yet -- see docs/architecture.md for
why, and sim/demo.py for a runnable, no-hardware demonstration of the
whole idea working end-to-end.
"""
from dataclasses import dataclass, field
from typing import Optional


# --- what a coordinator can suggest -----------------------------------------
@dataclass
class TeamDirective:
    """A suggestion from the coordinator. Never trusted blindly."""
    role: str                      # e.g. "lead", "block", "hold", "yield"
    instruction: str                # plain-language, same style as rai1j's instructions
    reason: str = ""                # why the coordinator thinks this, for logging/debugging


@dataclass
class Verdict:
    """Same shape as rai1j's Verdict -- PASS or BLOCK, with why."""
    passed: bool
    reason: str = ""

    @classmethod
    def ok(cls, reason: str = "") -> "Verdict":
        return cls(True, reason)

    @classmethod
    def block(cls, reason: str) -> "Verdict":
        return cls(False, reason)


# --- this car's own local rules, independent of the coordinator ------------
MAX_SPEED_CM_S = 60
SAFE_GAP_MM = 150


def validate(directive: TeamDirective, car_capabilities: set) -> Verdict:
    """Is this move even legal for THIS car's own hardware/rules? Plain
    code, no AI, no trust in the coordinator's judgement -- just like
    rai1j's validator.py checks an AI's plan against the primitive
    library, this checks a teammate's suggestion against what this
    specific car can actually and legally do."""
    known_roles = {"lead", "block", "hold", "yield", "formation"}
    if directive.role not in known_roles:
        return Verdict.block(f"unknown role '{directive.role}' -- ignoring, holding position")
    if directive.role in ("lead", "block") and "drive_motors" not in car_capabilities:
        return Verdict.block(f"role '{directive.role}' needs drive_motors, this car doesn't have it")
    return Verdict.ok(f"role '{directive.role}' is valid for this car")


def safety_check(directive: TeamDirective, front_mm: Optional[int]) -> Verdict:
    """Re-checked against THIS car's own real-time sensors, right before
    acting -- same idea as rai1j's safety.py. A coordinator a network
    hop away cannot know this car's instantaneous sensor state as well
    as the car itself does, so the car gets the final word."""
    if directive.role in ("lead", "block"):
        if front_mm is None:
            return Verdict.block("cannot see what's in front: refusing to advance")
        if front_mm < SAFE_GAP_MM:
            return Verdict.block(f"only {front_mm}mm free, less than {SAFE_GAP_MM}mm: refusing to advance")
    return Verdict.ok()


@dataclass
class CarAgent:
    """One physical car's local brain. capabilities/driver mirror rai1j's
    driver pattern (SimDriver/BuildHatDriver/C30DDriver) -- swap `driver`
    for a real one (e.g. a thin wrapper around C30DDriver) once there's
    real hardware to drive; this draft only needs read_distance()/drive()."""
    car_id: str
    capabilities: set = field(default_factory=lambda: {"drive_motors", "distance_sensor"})
    driver: object = None           # anything with .read_distance() and .drive(role)
    log: list = field(default_factory=list)

    def receive(self, directive: TeamDirective) -> str:
        v1 = validate(directive, self.capabilities)
        if not v1.passed:
            msg = f"[{self.car_id}] BLOCKED (validator): {v1.reason}"
            self.log.append(msg)
            return msg

        front_mm = self.driver.read_distance() if self.driver else None
        v2 = safety_check(directive, front_mm)
        if not v2.passed:
            msg = f"[{self.car_id}] BLOCKED (safety): {v2.reason}"
            self.log.append(msg)
            return msg

        result = self.driver.drive(directive.role) if self.driver else f"(no driver attached) would: {directive.role}"
        msg = f"[{self.car_id}] ACTED: {directive.role} -- {result}"
        self.log.append(msg)
        return msg

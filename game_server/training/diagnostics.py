"""Pair the public RL Sandbox decision callback with the next Gymnasium step."""

from dataclasses import dataclass

from rl_sandbox.models.training import PolicyDecision


@dataclass(frozen=True, slots=True)
class Decision:
    """Portable recording format shared by live frames and saved episodes."""

    observation: tuple[float, ...]
    probs: tuple[float, ...]

    @classmethod
    def from_policy(cls, decision: PolicyDecision) -> "Decision":
        return cls(tuple(decision.observation.tolist()), tuple(decision.probs.tolist()))


class DecisionBuffer:
    """The trainer reports one decision immediately before each step."""

    def __init__(self) -> None:
        self._pending: PolicyDecision | None = None

    def capture(self, decision: PolicyDecision) -> None:
        if self._pending is not None:
            raise RuntimeError("Previous decision is still pending")
        self._pending = decision

    def take(self, action: int) -> PolicyDecision:
        decision = self._pending
        if decision is None:
            raise RuntimeError("Missing decision for environment step")
        self._pending = None
        if decision.action != action:
            raise RuntimeError("Policy action does not match environment step")
        return decision

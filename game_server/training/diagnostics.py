"""Opt-in observation of the learner's original forward pass."""

from dataclasses import dataclass

from rl_sandbox.training.reinforce import ReinforceTrainer
from torch import Tensor, nn
from torch.utils.hooks import RemovableHandle


@dataclass(frozen=True, slots=True)
class Decision:
    observation: tuple[float, ...]
    probs: tuple[float, ...]


class DecisionProbe:
    """Hold at most one detached decision until the matching Gym step."""

    def __init__(self) -> None:
        self.pending: tuple[Tensor, Tensor] | None = None

    def attach(self, trainer: ReinforceTrainer) -> RemovableHandle:
        # RL Sandbox 0.4 has no public decision observer. Scope the hook to
        # this learner so a frozen opponent cannot overwrite its decision.
        return trainer._network.register_forward_hook(self._capture)

    def _capture(
        self, module: nn.Module, inputs: tuple[Tensor, ...], output: Tensor
    ) -> None:
        self.pending = inputs[0].detach(), output.detach()

    def take(self) -> Decision:
        if self.pending is None:
            raise RuntimeError("Missing decision for recorded step")
        observation, probs = self.pending
        self.pending = None
        return Decision(tuple(observation[0].tolist()), tuple(probs[0].tolist()))

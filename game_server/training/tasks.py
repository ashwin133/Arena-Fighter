"""Episode objectives independent of the layout and game physics."""

from math import hypot
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.game_objects.player import Player
from app.room.config import ArenaSettings


class EscapeCorner(BaseModel):
    """Leave the top-left corner before the first hit."""

    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)

    name: Literal["escape_corner"] = "escape_corner"
    distance: float = Field(default=500, gt=0)
    max_ticks: int = Field(default=300, gt=0)

    def validate_start(self, agent: Player, arena: ArenaSettings) -> None:
        if self.distance > hypot(arena.width, arena.height):
            raise ValueError("Escape distance exceeds the arena diagonal")
        if hypot(agent.x, agent.y) >= self.distance:
            raise ValueError("Agent must start inside the escape radius")

    def evaluate(
        self, agent: Player, previous_position: tuple[float, float]
    ) -> tuple[float, str | None]:
        # A hit takes priority even if the agent crosses the radius on this tick.
        if agent.hit_count:
            return -1.0, "hit"
        distance = hypot(agent.x, agent.y)
        progress = (distance - hypot(*previous_position)) / self.distance
        if distance >= self.distance:
            return progress + 1.0, "escaped"
        return progress, None

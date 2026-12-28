"""Initial conditions applied once, after the game creates its fighters."""

from pydantic import BaseModel, ConfigDict, Field

from app.game_objects.player import Player
from app.room.config import ArenaSettings


class Spawn(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)

    x: float = Field(ge=0)
    y: float = Field(ge=0)
    gun_angle: float = 0.0  # radians


class ArenaScenario(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(min_length=1)
    agent: Spawn
    opponents: tuple[Spawn, ...] = ()

    def apply(self, agent: Player, bots: list[Player], arena: ArenaSettings) -> None:
        """Pair opponents in the order BotSystem created them."""
        if len(self.opponents) != len(bots):
            raise ValueError(
                f"Scenario requires {len(self.opponents)} bots, got {len(bots)}"
            )
        spawns = (self.agent, *self.opponents)
        if any(s.x > arena.width or s.y > arena.height for s in spawns):
            raise ValueError("Scenario spawn outside arena bounds")
        for player, spawn in zip((agent, *bots), spawns, strict=True):
            player.x = spawn.x
            player.y = spawn.y
            player.gun_angle = spawn.gun_angle


def corner_spawn() -> ArenaScenario:
    return ArenaScenario(
        name="corner_escape",
        agent=Spawn(x=50, y=50),
        opponents=(Spawn(x=300, y=50), Spawn(x=50, y=300)),
    )

"""RL training package — registers ArenaFighter-v0 with Gymnasium on import."""

from gymnasium.envs.registration import register

ARENA_ENV_ID = "ArenaFighter-v0"

register(
    id=ARENA_ENV_ID,
    entry_point="training.arena_env:ArenaEnv",
)

DODGE_ENV_ID = "ArenaFighterDodge-v0"
register(id=DODGE_ENV_ID, entry_point="training.dodge_env:DodgeEnv")

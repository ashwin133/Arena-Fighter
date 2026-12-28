"""RL training package — registers ArenaFighter-v0 with Gymnasium on import."""

from gymnasium.envs.registration import register

ARENA_ENV_ID = "ArenaFighter-v0"

register(
    id=ARENA_ENV_ID,
    entry_point="training.arena_env:ArenaEnv",
)

DODGE_ENV_ID = "ArenaFighterDodge-v0"
register(id=DODGE_ENV_ID, entry_point="training.dodge:dodge_practice")

HOMING_DODGE_ENV_ID = "ArenaFighterHomingDodge-v0"
PURSUIT_ENV_ID = "ArenaFighterPursuit-v0"
register(id=HOMING_DODGE_ENV_ID, entry_point="training.dodge:homing_practice")
register(id=PURSUIT_ENV_ID, entry_point="training.dodge:pursuit_practice")

DODGE_TASKS = {
    "dodge": DODGE_ENV_ID,
    "homing-dodge": HOMING_DODGE_ENV_ID,
    "pursuit": PURSUIT_ENV_ID,
}

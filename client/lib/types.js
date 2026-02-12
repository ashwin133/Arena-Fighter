/**
 * @typedef {Object} RunResponse
 * @property {string} run_id
 * @property {string} game_token
 * @property {string} [ws_path]
 * @property {string} [ws_url]
 */

/**
 * @typedef {Object} HelloMessage
 * @property {"hello"} type
 * @property {string} run_id
 * @property {string} token
 */

/**
 * @typedef {Object} InputMessage
 * @property {"input"} type
 * @property {number} seq
 * @property {{ x: number, y: number }} move
 * @property {boolean} [fire]
 */

/**
 * @typedef {Object} CombatConfigPayload
 * @property {number} player_radius
 * @property {number} gun_barrel_length
 * @property {number} projectile_radius
 */

/**
 * @typedef {Object} WelcomeMessage
 * @property {"welcome"} type
 * @property {string} your_id
 * @property {number} tick_hz
 * @property {number} snapshot_hz
 * @property {CombatConfigPayload} combat
 */

/**
 * @typedef {Object} SnapshotPlayer
 * @property {string} id
 * @property {number} x
 * @property {number} y
 * @property {boolean} [is_you]
 * @property {number} [gun_angle]
 * @property {number} [score]
 */

/**
 * @typedef {Object} SnapshotProjectile
 * @property {string} id
 * @property {string} owner_id
 * @property {number} x
 * @property {number} y
 */

/**
 * @typedef {Object} SnapshotMessage
 * @property {"snapshot"} type
 * @property {number} tick
 * @property {{ id: string } | null} [you]
 * @property {SnapshotPlayer[]} [players]
 * @property {SnapshotProjectile[]} [projectiles]
 * @property {CombatConfigPayload} combat
 */

/**
 * @typedef {WelcomeMessage | SnapshotMessage} ServerMessage
 */

export {};

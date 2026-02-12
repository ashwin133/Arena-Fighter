/**
 * Convert pressed key codes into a normalized movement vector.
 * @param {Set<string>} pressedKeys
 * @returns {{ x: number, y: number }}
 */
export function computeMoveVector(pressedKeys) {
  const left = pressedKeys.has("KeyA") || pressedKeys.has("ArrowLeft");
  const right = pressedKeys.has("KeyD") || pressedKeys.has("ArrowRight");
  const up = pressedKeys.has("KeyW") || pressedKeys.has("ArrowUp");
  const down = pressedKeys.has("KeyS") || pressedKeys.has("ArrowDown");

  let x = 0;
  let y = 0;
  if (left) x -= 1;
  if (right) x += 1;
  if (up) y -= 1;
  if (down) y += 1;

  return normalizeVector(x, y);
}

/**
 * Determine whether the fire input is pressed.
 * @param {Set<string>} pressedKeys
 * @returns {boolean}
 */
export function computeFirePressed(pressedKeys) {
  return pressedKeys.has("Space");
}

/**
 * Normalize a vector so diagonal movement stays within unit length.
 * @param {number} x
 * @param {number} y
 * @returns {{ x: number, y: number }}
 */
function normalizeVector(x, y) {
  const clampedX = clamp(x, -1, 1);
  const clampedY = clamp(y, -1, 1);
  const length = Math.hypot(clampedX, clampedY);
  if (length > 1) {
    return { x: clampedX / length, y: clampedY / length };
  }
  return { x: clampedX, y: clampedY };
}

/**
 * Clamp a number to a min/max range.
 * @param {number} value
 * @param {number} minValue
 * @param {number} maxValue
 * @returns {number}
 */
function clamp(value, minValue, maxValue) {
  return Math.max(minValue, Math.min(value, maxValue));
}

export interface MovementVector {
  x: number;
  y: number;
}

export function computeMoveVector(pressedKeys: ReadonlySet<string>): MovementVector {
  const left = pressedKeys.has("KeyA") || pressedKeys.has("ArrowLeft");
  const right = pressedKeys.has("KeyD") || pressedKeys.has("ArrowRight");
  const up = pressedKeys.has("KeyW") || pressedKeys.has("ArrowUp");
  const down = pressedKeys.has("KeyS") || pressedKeys.has("ArrowDown");

  const x = Number(right) - Number(left);
  const y = Number(down) - Number(up);
  const length = Math.hypot(x, y);
  return length > 1 ? { x: x / length, y: y / length } : { x, y };
}

export function computeFirePressed(pressedKeys: ReadonlySet<string>): boolean {
  return pressedKeys.has("Space");
}

const GAMEPLAY_CODES = new Set([
  "Space",
  "ArrowUp",
  "ArrowDown",
  "ArrowLeft",
  "ArrowRight",
]);

export function shouldPreventGameplayScroll(event: {
  code?: string;
  altKey?: boolean;
  ctrlKey?: boolean;
  metaKey?: boolean;
  isEditingTarget?: boolean;
}): boolean {
  if (event.isEditingTarget || event.altKey || event.ctrlKey || event.metaKey) {
    return false;
  }
  return GAMEPLAY_CODES.has(event.code ?? "");
}

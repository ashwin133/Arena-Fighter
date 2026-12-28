import { compactPlayerLabel } from "../domain/leaderboard";
import type { SnapshotMessage, SnapshotPlayer, SnapshotProjectile } from "../protocol/types";
import type { RenderSnapshot } from "./FrameSource";
import { applyCombatConfig, DEFAULT_RENDER_CONFIG } from "./renderConfig";

const COLORS = {
  arena: "#0a101b",
  grid: "rgba(127, 219, 255, 0.075)",
  gridStrong: "rgba(127, 219, 255, 0.14)",
  boundary: "rgba(129, 224, 255, 0.38)",
  self: "#75e6ff",
  selfCore: "#e8fbff",
  opponent: "#a792ff",
  opponentCore: "#eee9ff",
  projectileSelf: "#ffc96b",
  projectileOther: "#ff6f7d",
};

interface Viewport {
  scale: number;
  offsetX: number;
  offsetY: number;
  size: number;
}

function lerp(start: number, end: number, alpha: number): number {
  return start + (end - start) * alpha;
}

function lerpAngle(start: number, end: number, alpha: number): number {
  const delta = ((end - start + Math.PI) % (Math.PI * 2)) - Math.PI;
  return start + delta * alpha;
}

function interpolatePlayer(
  current: SnapshotPlayer,
  previous: SnapshotPlayer | undefined,
  alpha: number,
): SnapshotPlayer {
  if (!previous) return current;
  return {
    ...current,
    x: lerp(previous.x, current.x, alpha),
    y: lerp(previous.y, current.y, alpha),
    gun_angle: lerpAngle(previous.gun_angle, current.gun_angle, alpha),
  };
}

function interpolateProjectile(
  current: SnapshotProjectile,
  previous: SnapshotProjectile | undefined,
  alpha: number,
): SnapshotProjectile {
  if (!previous) return current;
  return {
    ...current,
    x: lerp(previous.x, current.x, alpha),
    y: lerp(previous.y, current.y, alpha),
  };
}

function worldToScreen(x: number, y: number, viewport: Viewport): [number, number] {
  return [x * viewport.scale + viewport.offsetX, y * viewport.scale + viewport.offsetY];
}

function drawBackdrop(
  context: CanvasRenderingContext2D,
  width: number,
  height: number,
  viewport: Viewport,
  now: number,
  gridStep: number,
): void {
  const background = context.createRadialGradient(
    width * 0.5,
    height * 0.42,
    10,
    width * 0.5,
    height * 0.5,
    Math.max(width, height) * 0.72,
  );
  background.addColorStop(0, "#15243a");
  background.addColorStop(0.45, "#0c1524");
  background.addColorStop(1, COLORS.arena);
  context.fillStyle = background;
  context.fillRect(0, 0, width, height);

  context.save();
  context.beginPath();
  context.rect(viewport.offsetX, viewport.offsetY, viewport.size, viewport.size);
  context.clip();

  for (let coordinate = 0; coordinate <= 2000; coordinate += gridStep) {
    const screen = coordinate * viewport.scale;
    const strong = coordinate % (gridStep * 5) === 0;
    context.strokeStyle = strong ? COLORS.gridStrong : COLORS.grid;
    context.lineWidth = strong ? 1.2 : 0.7;
    context.beginPath();
    context.moveTo(viewport.offsetX + screen, viewport.offsetY);
    context.lineTo(viewport.offsetX + screen, viewport.offsetY + viewport.size);
    context.stroke();
    context.beginPath();
    context.moveTo(viewport.offsetX, viewport.offsetY + screen);
    context.lineTo(viewport.offsetX + viewport.size, viewport.offsetY + screen);
    context.stroke();
  }

  const sweepY = viewport.offsetY + ((now * 0.025) % Math.max(1, viewport.size));
  const sweep = context.createLinearGradient(0, sweepY - 30, 0, sweepY + 30);
  sweep.addColorStop(0, "rgba(117, 230, 255, 0)");
  sweep.addColorStop(0.5, "rgba(117, 230, 255, 0.035)");
  sweep.addColorStop(1, "rgba(117, 230, 255, 0)");
  context.fillStyle = sweep;
  context.fillRect(viewport.offsetX, sweepY - 30, viewport.size, 60);
  context.restore();

  context.save();
  context.strokeStyle = COLORS.boundary;
  context.lineWidth = 1.5;
  context.shadowColor = "rgba(117, 230, 255, 0.34)";
  context.shadowBlur = 15;
  context.strokeRect(
    viewport.offsetX + 0.75,
    viewport.offsetY + 0.75,
    viewport.size - 1.5,
    viewport.size - 1.5,
  );
  context.restore();
}

interface LabelPosition {
  x: number;
  y: number;
  halfWidth: number;
}

function drawPlayerLabel(
  context: CanvasRenderingContext2D,
  viewport: Viewport,
  player: SnapshotPlayer,
  isYou: boolean,
  x: number,
  y: number,
  radius: number,
  labels: LabelPosition[],
  selfLabel: string,
): void {
  const label = isYou ? selfLabel : compactPlayerLabel(player.id);

  context.font = `600 ${Math.max(11, Math.min(12, viewport.scale * 26))}px "IBM Plex Mono", monospace`;
  context.textAlign = "center";
  context.textBaseline = "middle";
  const halfWidth = Math.ceil(context.measureText(label).width / 2) + 6;
  const left = viewport.offsetX + halfWidth;
  const right = viewport.offsetX + viewport.size - halfWidth;
  const center = Math.max(left, Math.min(x, right));
  const distance = radius + 18;
  const candidates = [y - distance, y + distance, y - distance - 21, y + distance + 21];
  const baseline = candidates.find((row) =>
    row >= viewport.offsetY + 10 && row <= viewport.offsetY + viewport.size - 10 &&
    labels.every((other) => Math.abs(other.y - row) >= 20 ||
      Math.abs(other.x - center) >= other.halfWidth + halfWidth + 2),
  );
  if (baseline === undefined) return;
  labels.push({ x: center, y: baseline, halfWidth });

  context.fillStyle = isYou ? "#e1fbff" : "#e2ddff";
  context.fillText(label, center, baseline);
}

function drawPlayer(
  context: CanvasRenderingContext2D,
  player: SnapshotPlayer,
  viewport: Viewport,
  radiusWorld: number,
  gunLengthWorld: number,
  isYou: boolean,
  hitAge: number,
  freezePulse: number,
  labels: LabelPosition[],
  selfLabel: string,
): void {
  const [x, y] = worldToScreen(player.x, player.y, viewport);
  const radius = Math.max(5, radiusWorld * viewport.scale);
  const gunLength = Math.max(10, gunLengthWorld * viewport.scale);
  const color = isYou ? COLORS.self : COLORS.opponent;
  const core = isYou ? COLORS.selfCore : COLORS.opponentCore;

  context.save();
  context.shadowColor = color;
  context.shadowBlur = isYou ? 22 : 14;
  context.fillStyle = `${color}26`;
  context.beginPath();
  context.arc(x, y, radius * 1.7, 0, Math.PI * 2);
  context.fill();

  const body = context.createRadialGradient(
    x - radius * 0.25,
    y - radius * 0.25,
    radius * 0.08,
    x,
    y,
    radius,
  );
  body.addColorStop(0, core);
  body.addColorStop(0.24, color);
  body.addColorStop(1, isYou ? "#126c82" : "#47368d");
  context.fillStyle = body;
  context.beginPath();
  context.arc(x, y, radius, 0, Math.PI * 2);
  context.fill();
  context.shadowBlur = 0;
  context.strokeStyle = isYou ? "rgba(220, 250, 255, 0.95)" : "rgba(214, 203, 255, 0.75)";
  context.lineWidth = isYou ? 2 : 1.25;
  context.stroke();

  const cooldown = player.cooldown_seconds ?? 0;
  if (player.frozen) {
    context.save();
    context.fillStyle = `rgba(255, 222, 230, ${0.7 * freezePulse})`;
    context.beginPath();
    context.arc(x, y, radius, 0, Math.PI * 2);
    context.fill();
    context.shadowColor = "#ff284e";
    context.shadowBlur = 4 + 16 * freezePulse;
    context.strokeStyle = "#ff384f";
    context.lineWidth = 3;
    const top = -Math.PI / 2;
    const remaining = (player.freeze_fraction ?? 1) * Math.PI * 2;
    context.beginPath();
    context.arc(x, y, radius + 4, top, top + remaining);
    context.stroke();
    context.restore();
  }
  if (cooldown > 0 && !player.frozen) {
    context.save();
    context.setLineDash([4, 3]);
    context.strokeStyle = "#ffcf81";
    context.lineWidth = 2;
    context.beginPath();
    context.arc(x, y, radius + 4, 0, Math.PI * 2);
    context.stroke();
    context.restore();
  }
  if (hitAge < 200) {
    context.save();
    context.globalAlpha = 1 - hitAge / 200;
    context.fillStyle = player.frozen ? "#ff7289" : "#ffcf81";
    context.shadowColor = "#ff284e";
    context.shadowBlur = 18;
    context.strokeStyle = context.fillStyle;
    context.beginPath();
    context.arc(x, y, radius + 3 + hitAge * 0.08, 0, Math.PI * 2);
    context.stroke();
    context.restore();
  }

  const barrelStart = radius * 0.65;
  context.strokeStyle = core;
  context.lineWidth = Math.max(2.5, radius * 0.26);
  context.lineCap = "round";
  context.beginPath();
  context.moveTo(
    x + Math.cos(player.gun_angle) * barrelStart,
    y + Math.sin(player.gun_angle) * barrelStart,
  );
  context.lineTo(
    x + Math.cos(player.gun_angle) * (radius + gunLength),
    y + Math.sin(player.gun_angle) * (radius + gunLength),
  );
  context.stroke();

  drawPlayerLabel(context, viewport, player, isYou, x, y, radius, labels, selfLabel);
  context.restore();
}

function drawProjectile(
  context: CanvasRenderingContext2D,
  projectile: SnapshotProjectile,
  viewport: Viewport,
  radiusWorld: number,
  isSelf: boolean,
): void {
  const [x, y] = worldToScreen(projectile.x, projectile.y, viewport);
  const radius = Math.max(2.25, radiusWorld * viewport.scale);
  const color = isSelf ? COLORS.projectileSelf : COLORS.projectileOther;
  const velocityLength = Math.hypot(projectile.vx, projectile.vy);
  const trailScale = velocityLength > 0 ? Math.min(22, velocityLength * viewport.scale * 0.024) : 0;
  const trailX = velocityLength > 0 ? (projectile.vx / velocityLength) * trailScale : 0;
  const trailY = velocityLength > 0 ? (projectile.vy / velocityLength) * trailScale : 0;

  context.save();
  const trail = context.createLinearGradient(x - trailX, y - trailY, x, y);
  trail.addColorStop(0, `${color}00`);
  trail.addColorStop(1, `${color}bb`);
  context.strokeStyle = trail;
  context.lineWidth = Math.max(1.5, radius * 1.2);
  context.lineCap = "round";
  context.beginPath();
  context.moveTo(x - trailX, y - trailY);
  context.lineTo(x, y);
  context.stroke();

  context.shadowColor = color;
  context.shadowBlur = 16;
  context.fillStyle = color;
  context.beginPath();
  context.arc(x, y, radius, 0, Math.PI * 2);
  context.fill();
  context.restore();
}

function drawEmptyState(
  context: CanvasRenderingContext2D,
  width: number,
  height: number,
  label: string,
): void {
  context.save();
  context.textAlign = "center";
  context.fillStyle = "rgba(213, 234, 245, 0.42)";
  context.font = '500 11px "IBM Plex Mono", monospace';
  context.fillText(label.toUpperCase(), width / 2, height / 2);
  context.restore();
}

export function resizeCanvas(canvas: HTMLCanvasElement): void {
  const bounds = canvas.getBoundingClientRect();
  const density = Math.min(window.devicePixelRatio || 1, 2);
  const width = Math.max(1, Math.round(bounds.width * density));
  const height = Math.max(1, Math.round(bounds.height * density));
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }
}

function drawTrails(
  context: CanvasRenderingContext2D,
  viewport: Viewport,
  history: readonly SnapshotMessage[],
): void {
  context.save();
  context.lineWidth = 2;
  context.globalAlpha = 0.55;
  for (const player of history.at(-1)?.players ?? []) {
    context.beginPath();
    context.strokeStyle = player.is_you ? COLORS.self : COLORS.opponent;
    for (const frame of history) {
      const point = frame.players.find(item => item.id === player.id);
      if (point) context.lineTo(...worldToScreen(point.x, point.y, viewport));
    }
    context.stroke();
  }
  context.restore();
}

export function renderArena(
  canvas: HTMLCanvasElement,
  frame: RenderSnapshot,
  now: number,
  reducedMotion = false,
): void {
  const context = canvas.getContext("2d");
  if (!context) return;
  const density = Math.min(window.devicePixelRatio || 1, 2);
  const width = canvas.width / density;
  const height = canvas.height / density;
  context.setTransform(density, 0, 0, density, 0, 0);
  context.clearRect(0, 0, width, height);

  const arenaSize = frame.arenaSize ?? DEFAULT_RENDER_CONFIG.arenaSize;
  const size = Math.max(1, Math.min(width, height));
  const viewport: Viewport = {
    size,
    scale: size / arenaSize,
    offsetX: (width - size) / 2,
    offsetY: (height - size) / 2,
  };
  const currentPlayerId = frame.welcome?.your_id ?? frame.current?.you?.id ?? "";
  const hitAge = (id: string) => Math.max(0, now - (frame.hits.get(id) ?? -Infinity));
  const age = hitAge(currentPlayerId);
  if (!reducedMotion && age < 100) {
    const amplitude = 3.5 * (1 - age / 100);
    viewport.offsetX += Math.cos(age * 0.21) * amplitude;
    viewport.offsetY += Math.sin(age * 0.29) * amplitude;
  }
  const config = applyCombatConfig(
    DEFAULT_RENDER_CONFIG,
    frame.current?.combat ?? frame.welcome?.combat,
  );
  drawBackdrop(context, width, height, viewport, now, config.gridStep);

  if (!frame.current) {
    drawEmptyState(context, width, height, frame.welcome ? "Awaiting first snapshot" : "Establishing arena link");
    return;
  }

  if (frame.trail) drawTrails(context, viewport, frame.trail);
  const previousPlayers = new Map(frame.previous?.players.map((player) => [player.id, player]));

  const freezePulse = reducedMotion ? 0 : 0.5 + 0.5 * Math.cos(now * Math.PI / 250);
  const labels: LabelPosition[] = [];
  // Reserve the local label first when fighters cluster.
  const players = [...frame.current.players].sort((a, b) =>
    Number(b.id === currentPlayerId) - Number(a.id === currentPlayerId),
  );
  for (const player of players) {
    drawPlayer(
      context,
      interpolatePlayer(player, previousPlayers.get(player.id), frame.alpha),
      viewport,
      config.playerRadius,
      config.gunLength,
      player.id === currentPlayerId || player.is_you,
      reducedMotion ? Infinity : hitAge(player.id),
      freezePulse,
      labels,
      frame.selfLabel ?? "YOU",
    );
  }

  const previousProjectiles = new Map(
    frame.previous?.projectiles.map((projectile) => [projectile.id, projectile]),
  );
  for (const projectile of frame.current.projectiles) {
    drawProjectile(
      context,
      interpolateProjectile(projectile, previousProjectiles.get(projectile.id), frame.alpha),
      viewport,
      config.projectileRadius,
      projectile.owner_id === currentPlayerId,
    );
  }

  if (!reducedMotion && age < 250) {
    context.save();
    context.scale(width, height);
    const glow = context.createRadialGradient(0.5, 0.5, 0.3, 0.5, 0.5, 0.68);
    glow.addColorStop(0, "#ff123600");
    glow.addColorStop(1, "#ff1236a0");
    context.globalAlpha = 1 - age / 250;
    context.fillStyle = glow;
    context.fillRect(0, 0, 1, 1);
    context.restore();
  }
}

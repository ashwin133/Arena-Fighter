/**
 * Draw the arena grid lines.
 * @param {CanvasRenderingContext2D} ctx
 * @param {number} arenaSize
 * @param {number} scale
 * @param {number} offsetX
 * @param {number} offsetY
 * @param {number} step
 */
const drawGrid = (ctx, arenaSize, scale, offsetX, offsetY, step) => {
  ctx.save();
  ctx.strokeStyle = "rgba(255, 255, 255, 0.06)";
  ctx.lineWidth = 1;
  for (let x = 0; x <= arenaSize; x += step) {
    const screenX = x * scale + offsetX;
    ctx.beginPath();
    ctx.moveTo(screenX, offsetY);
    ctx.lineTo(screenX, arenaSize * scale + offsetY);
    ctx.stroke();
  }
  for (let y = 0; y <= arenaSize; y += step) {
    const screenY = y * scale + offsetY;
    ctx.beginPath();
    ctx.moveTo(offsetX, screenY);
    ctx.lineTo(arenaSize * scale + offsetX, screenY);
    ctx.stroke();
  }
  ctx.restore();
};

const numberOrDefault = (value, fallback) =>
  Number.isFinite(value) ? value : fallback;

const colorOrDefault = (value, fallback) =>
  typeof value === "string" && value.trim().length > 0 ? value : fallback;

const worldToScreenSize = (value, scale, minPixels) =>
  Math.max(minPixels, value * scale);

/**
 * Draw a gun line from the player center.
 * @param {CanvasRenderingContext2D} ctx
 * @param {number} x
 * @param {number} y
 * @param {number} angle
 * @param {number} radius
 * @param {number} length
 * @param {number} width
 * @param {string} color
 */
const drawGun = (ctx, x, y, angle, radius, length, width, color) => {
  const startX = x + Math.cos(angle) * radius;
  const startY = y + Math.sin(angle) * radius;
  const endX = x + Math.cos(angle) * (radius + length);
  const endY = y + Math.sin(angle) * (radius + length);
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(startX, startY);
  ctx.lineTo(endX, endY);
  ctx.stroke();
  ctx.restore();
};

/**
 * Draw projectile markers.
 * @param {CanvasRenderingContext2D} ctx
 * @param {Array<{ x: number, y: number, vx?: number, vy?: number, owner_id: string }>} projectiles
 * @param {number} scale
 * @param {number} offsetX
 * @param {number} offsetY
 * @param {string | null} youId
 * @param {object} config
 */
const drawProjectiles = (
  ctx,
  projectiles,
  scale,
  offsetX,
  offsetY,
  youId,
  radius,
  colorSelf,
  colorOther
) => {
  if (!projectiles || projectiles.length === 0) {
    return;
  }
  ctx.save();
  projectiles.forEach((projectile) => {
    const x = projectile.x * scale + offsetX;
    const y = projectile.y * scale + offsetY;
    const isSelf = youId && projectile.owner_id === youId;
    ctx.beginPath();
    ctx.fillStyle = isSelf ? colorSelf : colorOther;
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fill();
  });
  ctx.restore();
};

/**
 * Resize the canvas to match device pixels while keeping CSS size.
 * @param {HTMLCanvasElement} canvas
 * @param {CanvasRenderingContext2D} ctx
 */
export const resizeCanvas = (canvas, ctx) => {
  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.floor(rect.width * dpr);
  canvas.height = Math.floor(rect.height * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
};

/**
 * Render a single frame from the latest snapshot state.
 * @param {HTMLCanvasElement} canvas
 * @param {CanvasRenderingContext2D} ctx
 * @param {object} state
 * @param {object} config
 */
export const renderFrame = (canvas, ctx, state, config) => {
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  ctx.clearRect(0, 0, width, height);

  const scale = Math.min(width, height) / state.arenaSize;
  const arenaWidth = state.arenaSize * scale;
  const arenaHeight = state.arenaSize * scale;
  const offsetX = (width - arenaWidth) / 2;
  const offsetY = (height - arenaHeight) / 2;

  drawGrid(ctx, state.arenaSize, scale, offsetX, offsetY, config.gridStep);

  const playerRadiusWorld = numberOrDefault(config.playerRadiusWorld, 10);
  const gunLengthWorld = numberOrDefault(config.gunLengthWorld, 20);
  const projectileRadiusWorld = numberOrDefault(config.projectileRadiusWorld, 4);
  const playerRadius = worldToScreenSize(playerRadiusWorld, scale, 2);
  const gunLength = worldToScreenSize(gunLengthWorld, scale, 4);
  const gunWidth = numberOrDefault(config.gunWidth, 4);
  const gunColorSelf = colorOrDefault(config.gunColorSelf, "#ffffff");
  const gunColorOther = colorOrDefault(config.gunColorOther, "#a0c4ff");
  const projectileRadius = worldToScreenSize(projectileRadiusWorld, scale, 2);
  const projectileColorSelf = colorOrDefault(
    config.projectileColorSelf,
    "#ffd166"
  );
  const projectileColorOther = colorOrDefault(
    config.projectileColorOther,
    "#f94144"
  );

  ctx.save();
  ctx.strokeStyle = "rgba(255, 255, 255, 0.2)";
  ctx.lineWidth = 2;
  ctx.strokeRect(offsetX, offsetY, arenaWidth, arenaHeight);
  ctx.restore();

  const snapshot = state.snapshot;
  if (snapshot) {
    const you = snapshot.you;
    const players =
      snapshot.players && snapshot.players.length > 0
        ? snapshot.players
        : you
          ? [you]
          : [];
    players.forEach((player) => {
      const x = player.x * scale + offsetX;
      const y = player.y * scale + offsetY;
      const isYou = player.is_you || (you && player.id === you.id);
      ctx.beginPath();
      ctx.fillStyle = isYou ? "#ff6b3d" : "#1f9bb3";
      ctx.arc(x, y, playerRadius, 0, Math.PI * 2);
      ctx.fill();
      if (isYou) {
        ctx.strokeStyle = "rgba(255, 255, 255, 0.8)";
        ctx.lineWidth = 2;
        ctx.stroke();
      }
      drawGun(
        ctx,
        x,
        y,
        player.gun_angle ?? 0,
        playerRadius,
        gunLength,
        gunWidth,
        isYou ? gunColorSelf : gunColorOther
      );
    });
    drawProjectiles(
      ctx,
      snapshot.projectiles || [],
      scale,
      offsetX,
      offsetY,
      you ? you.id : null,
      projectileRadius,
      projectileColorSelf,
      projectileColorOther
    );
  }
};

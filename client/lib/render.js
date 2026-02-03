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

  ctx.save();
  ctx.strokeStyle = "rgba(255, 255, 255, 0.2)";
  ctx.lineWidth = 2;
  ctx.strokeRect(offsetX, offsetY, arenaWidth, arenaHeight);
  ctx.restore();

  const snapshot = state.snapshot;
  if (!snapshot || !snapshot.players) {
    return;
  }

  const you = snapshot.you;
  snapshot.players.forEach((player) => {
    const x = player.x * scale + offsetX;
    const y = player.y * scale + offsetY;
    const isYou = player.is_you || (you && player.id === you.id);
    ctx.beginPath();
    ctx.fillStyle = isYou ? "#ff6b3d" : "#1f9bb3";
    ctx.arc(
      x,
      y,
      isYou ? config.playerRadiusSelf : config.playerRadius,
      0,
      Math.PI * 2
    );
    ctx.fill();
    if (isYou) {
      ctx.strokeStyle = "rgba(255, 255, 255, 0.8)";
      ctx.lineWidth = 2;
      ctx.stroke();
    }

    const gunAngle =
      typeof player.gun_angle === "number" ? player.gun_angle : 0;
    const gunLength = config.gunLength;
    const gunWidth = config.gunWidth;
    const baseRadius = isYou ? config.playerRadiusSelf : config.playerRadius;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(gunAngle);
    ctx.fillStyle = isYou ? config.gunColorSelf : config.gunColor;
    ctx.beginPath();
    ctx.moveTo(baseRadius, -gunWidth / 2);
    ctx.lineTo(baseRadius + gunLength, 0);
    ctx.lineTo(baseRadius, gunWidth / 2);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  });

  if (snapshot.projectiles && snapshot.projectiles.length > 0) {
    ctx.save();
    ctx.fillStyle = config.projectileColor;
    snapshot.projectiles.forEach((projectile) => {
      const x = projectile.x * scale + offsetX;
      const y = projectile.y * scale + offsetY;
      ctx.beginPath();
      ctx.arc(x, y, config.projectileRadius, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.restore();
  }
};

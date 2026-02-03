/**
 * Fetch a required DOM element by id or throw.
 * @param {string} id
 * @returns {HTMLElement}
 */
const getElement = (id) => {
  const element = document.getElementById(id);
  if (!element) {
    throw new Error(`Missing element: #${id}`);
  }
  return element;
};

/**
 * Initialize DOM references and canvas rendering context.
 * @returns {{ elements: Record<string, HTMLElement>, ctx: CanvasRenderingContext2D }}
 */
export const initDom = () => {
  const elements = {
    status: getElement("status"),
    authInfo: getElement("authInfo"),
    runId: getElement("runId"),
    wsState: getElement("wsState"),
    tick: getElement("tickValue"),
    playerCount: getElement("playerCount"),
    scoreList: getElement("scoreList"),
    email: getElement("email"),
    password: getElement("password"),
    authForm: getElement("authForm"),
    registerBtn: getElement("registerBtn"),
    loginBtn: getElement("loginBtn"),
    playBtn: getElement("playBtn"),
    disconnectBtn: getElement("disconnectBtn"),
    canvas: getElement("arena"),
  };

  if (!(elements.canvas instanceof HTMLCanvasElement)) {
    throw new Error("Arena canvas is missing or invalid.");
  }

  const ctx = elements.canvas.getContext("2d");
  if (!ctx) {
    throw new Error("Canvas 2D context is unavailable.");
  }

  return { elements, ctx };
};

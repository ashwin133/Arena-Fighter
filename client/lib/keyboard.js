const SCROLL_BLOCKED_CODES = new Set([
  "Space",
  "ArrowUp",
  "ArrowDown",
  "ArrowLeft",
  "ArrowRight",
  "Numpad2",
  "Numpad4",
  "Numpad6",
  "Numpad8",
  "Numpad5",
]);

const SCROLL_BLOCKED_KEYS = new Set([
  " ",
  "Spacebar",
  "ArrowUp",
  "ArrowDown",
  "ArrowLeft",
  "ArrowRight",
]);

/**
 * Decide whether a keyboard event should prevent default page scrolling.
 * @param {{
 *  code?: string,
 *  key?: string,
 *  altKey?: boolean,
 *  ctrlKey?: boolean,
 *  metaKey?: boolean,
 *  isEditingTarget?: boolean,
 * }} event
 * @returns {boolean}
 */
export const shouldPreventGameplayScroll = (event) => {
  if (event.isEditingTarget) {
    return false;
  }
  if (event.altKey || event.ctrlKey || event.metaKey) {
    return false;
  }
  return (
    SCROLL_BLOCKED_CODES.has(event.code || "") ||
    SCROLL_BLOCKED_KEYS.has(event.key || "")
  );
};

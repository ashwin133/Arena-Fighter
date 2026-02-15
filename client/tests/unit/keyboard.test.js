import { describe, expect, it } from "vitest";

import { shouldPreventGameplayScroll } from "../../lib/keyboard.js";

describe("shouldPreventGameplayScroll", () => {
  it("blocks space and arrow movement keys", () => {
    expect(shouldPreventGameplayScroll({ code: "Space" })).toBe(true);
    expect(shouldPreventGameplayScroll({ key: "ArrowDown" })).toBe(true);
  });

  it("does not block when typing in an editable target", () => {
    expect(
      shouldPreventGameplayScroll({ code: "Space", isEditingTarget: true })
    ).toBe(false);
  });

  it("does not block modified shortcuts", () => {
    expect(
      shouldPreventGameplayScroll({ code: "Space", ctrlKey: true })
    ).toBe(false);
    expect(
      shouldPreventGameplayScroll({ code: "Space", metaKey: true })
    ).toBe(false);
  });

  it("does not block unrelated keys", () => {
    expect(shouldPreventGameplayScroll({ code: "KeyK", key: "k" })).toBe(false);
  });
});

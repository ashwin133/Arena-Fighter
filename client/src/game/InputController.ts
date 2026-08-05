import { computeFirePressed, computeMoveVector, shouldPreventGameplayScroll } from "../domain/inputs";
import type { InputMessage } from "../protocol/types";

const INPUT_HZ = 30;

function isEditableTarget(target: EventTarget | null): boolean {
  return (
    target instanceof HTMLInputElement ||
    target instanceof HTMLTextAreaElement ||
    target instanceof HTMLSelectElement ||
    (target instanceof HTMLElement && target.isContentEditable)
  );
}

export class InputController {
  private readonly pressedKeys = new Set<string>();
  private timer: number | null = null;
  private sequence = 0;

  constructor(private readonly send: (message: InputMessage) => void) {}

  start(): void {
    if (this.timer !== null) return;
    this.sequence = 0;
    window.addEventListener("keydown", this.handleKeyDown, { capture: true });
    window.addEventListener("keyup", this.handleKeyUp, { capture: true });
    window.addEventListener("blur", this.clear);
    document.addEventListener("visibilitychange", this.handleVisibilityChange);
    this.timer = window.setInterval(() => this.flush(), 1000 / INPUT_HZ);
  }

  stop(): void {
    if (this.timer !== null) {
      window.clearInterval(this.timer);
      this.timer = null;
    }
    window.removeEventListener("keydown", this.handleKeyDown, { capture: true });
    window.removeEventListener("keyup", this.handleKeyUp, { capture: true });
    window.removeEventListener("blur", this.clear);
    document.removeEventListener("visibilitychange", this.handleVisibilityChange);
    this.clear();
  }

  private readonly handleKeyDown = (event: KeyboardEvent): void => {
    const editing = isEditableTarget(event.target);
    if (
      shouldPreventGameplayScroll({
        code: event.code,
        altKey: event.altKey,
        ctrlKey: event.ctrlKey,
        metaKey: event.metaKey,
        isEditingTarget: editing,
      })
    ) {
      event.preventDefault();
    }
    if (!editing) this.pressedKeys.add(event.code);
  };

  private readonly handleKeyUp = (event: KeyboardEvent): void => {
    if (
      shouldPreventGameplayScroll({
        code: event.code,
        altKey: event.altKey,
        ctrlKey: event.ctrlKey,
        metaKey: event.metaKey,
        isEditingTarget: isEditableTarget(event.target),
      })
    ) {
      event.preventDefault();
    }
    this.pressedKeys.delete(event.code);
  };

  private readonly clear = (): void => {
    this.pressedKeys.clear();
  };

  private readonly handleVisibilityChange = (): void => {
    if (document.visibilityState === "hidden") this.clear();
  };

  private flush(): void {
    this.sequence += 1;
    this.send({
      type: "input",
      seq: this.sequence,
      move: computeMoveVector(this.pressedKeys),
      fire: computeFirePressed(this.pressedKeys),
    });
  }
}

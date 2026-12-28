# Client Standards

1. **Keep boundaries typed.** Use strict TypeScript, avoid `any`, and validate
   untrusted HTTP/WebSocket payloads at the boundary with Zod.
2. **Keep the server authoritative.** Send normalized movement/fire intent only;
   never simulate canonical positions or scores in the browser.
3. **Separate UI and frame state.** React owns screens and HUD state. Canvas owns
   high-frequency rendering through `requestAnimationFrame`. A
   `FrameSource` supplies the snapshot and clock for each draw.
4. **Make lifecycle ownership explicit.** `GameSession` owns sockets and input
   listeners, ignores stale sockets, and releases everything on exit/unmount.
5. **Surface every state.** Loading, empty, disconnected, malformed-message, and
   API-error states must have readable user feedback and safe retry paths.
6. **Build accessibly.** Preserve semantic forms, labels, live regions, keyboard
   focus, sufficient contrast, reduced-motion support, and responsive layouts.
7. **Keep domain logic pure.** Input normalization, leaderboard shaping, and
   overlay presentation belong in independently tested functions.
8. **Render efficiently.** Account for device pixel ratio, resize with the
   container, cache what is stable, and interpolate snapshots only for display.
9. **Test at the right level.** Unit-test protocol/input/presentation logic,
   component-test important interactions, and maintain one real-stack Playwright
   path from registration through a live WebSocket arena.
10. **Keep audio consensual and owned.** Music starts only from an explicit user
    action, pauses with page visibility, and releases Web Audio resources on stop.
11. **Pass the client gate.** Before merging run lint, typecheck, unit tests, the
    production build, and E2E when the stack is available.

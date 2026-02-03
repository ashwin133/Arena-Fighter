# Client Standards (POC)

Purpose: keep the client readable, robust, and low‑bug while it remains a
lightweight POC.

1) Single source of truth
   - Keep UI state in one place (`state` in `app.js`) and update the DOM via
     small helpers. Avoid duplicating state in the DOM and in JS.

2) Explicit UI feedback
   - Every user action must update visible status (busy, success, error).
   - Disable buttons while requests are in flight to prevent duplicate calls.

3) Input validation and guardrails
   - Validate required fields before sending requests.
   - Clamp or normalize all inputs sent over the socket.

4) Predictable flow
   - Auth -> create run -> connect WS -> send inputs -> render snapshots.
   - Avoid side effects outside this order unless explicitly documented.

5) Error visibility (no silent failures)
   - Catch network/JSON errors and surface a readable message.
   - Avoid swallowing exceptions without a status update.

6) Accessibility basics
   - Use semantic forms, labels, and focus styles.
   - Use `aria-live` for status updates.

7) Consistent visual system
   - Use a small set of CSS variables (color, spacing, radius).
   - Keep typography and spacing consistent across cards and buttons.

8) Responsive by default
   - Layout must collapse to a single column cleanly on small screens.
   - Avoid fixed pixel widths unless needed for readability.

9) Performance hygiene
   - Use `requestAnimationFrame` for rendering.
   - Avoid work inside render that can be cached or computed once.

10) Automated tests
    - Add unit tests for pure logic (movement, state helpers).
    - Add E2E coverage for auth -> run -> WS connect.
    - Ensure Playwright browser binaries are installed (postinstall or documented).

11) Minimal dependencies
    - Keep the POC free of build steps unless needed.
    - Prefer plain JS/CSS/HTML for now.

12) Type safety direction
    - TypeScript is recommended once the client grows beyond POC.
    - If migrating, use strict settings and avoid `any`.

13) Documentation and checks
    - Update this file and certify each standard whenever this area changes.

Change certification template (fill in PR response):
- [ ] 1) Single source of truth
- [ ] 2) Explicit UI feedback
- [ ] 3) Input validation and guardrails
- [ ] 4) Predictable flow
- [ ] 5) Error visibility
- [ ] 6) Accessibility basics
- [ ] 7) Consistent visual system
- [ ] 8) Responsive by default
- [ ] 9) Performance hygiene
- [ ] 10) Automated tests
- [ ] 11) Minimal dependencies
- [ ] 12) Type safety direction
- [ ] 13) Documentation and checks

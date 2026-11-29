Last refreshed: 2026-11-27

# UI and UX design principles

Working reference. Standards status: WCAG 2.2 (W3C Recommendation, 12 Dec 2024) is the current conformance target; WCAG 3.0 is still a Working Draft (latest drafts Sept 2026) and does not replace WCAG 2. Target WCAG 2.2 Level AA.

## Usability heuristics (Nielsen Norman Group, 10 heuristics)

- Show system status with prompt feedback for every action — users need to know what is happening.
- Use the users' words and real-world conventions, in a logical order — matches their mental model.
- Give a clear way to cancel, go back or undo — users make mistakes and need an "emergency exit".
- Keep terms, controls and behaviour consistent within the product and with platform conventions — reduces learning.
- Prevent errors: remove error-prone conditions and confirm risky actions — cheaper than recovery.
- Keep options and needed information visible — recognition is easier than recall.
- Offer shortcuts for experts without burdening novices — flexibility and efficiency.
- Cut irrelevant or rarely needed content — every extra element competes with what matters.
- Write error messages in plain language that name the problem and suggest a fix — helps recovery.
- Provide concise, searchable, task-focused help, ideally in context — some users will need it.

## Visual hierarchy and layout

- Make the most important content and the primary action the most prominent — supports aesthetic and minimalist design (heuristic 8).
- Group related items and separate unrelated ones with space — structure reads before words do.
- Never convey meaning by colour alone; add text, shape or icon — WCAG 1.4.1; Apple HIG and Android guidance agree.
- Use more than one visual cue for links and actions — Android accessibility guidance.
- Keep body text at a legible size: Android body no smaller than 12sp; Apple iOS default 17pt, minimum 11pt; on the web size text in rem so user settings apply — platform guidance and MDN.

## Accessibility: WCAG 2.2 Level AA essentials

Perceivable
- Keep text contrast at 4.5:1 or more (3:1 for large text) — WCAG 1.4.3; readable for low vision.
- Keep contrast of UI component boundaries, states and meaningful graphics at 3:1 — WCAG 1.4.11.
- Give every meaningful image a text alternative; mark decorative images as decorative — WCAG 1.1.1.
- Let text resize to 200% without loss of content or function — WCAG 1.4.4.
- Reflow to 320 CSS px wide with no two-way scrolling — WCAG 1.4.10; zoom and small screens.
- Survive user text spacing (line 1.5x, paragraph 2x, letter 0.12em, word 0.16em) — WCAG 1.4.12.

Operable
- Make everything work by keyboard, with no keyboard traps — WCAG 2.1.1, 2.1.2.
- Keep a visible focus indicator — WCAG 2.4.7.
- Never let sticky headers, banners or overlays fully hide the focused element — WCAG 2.4.11 Focus Not Obscured (Minimum), new in 2.2.
- Provide a single-pointer alternative (click/tap) to any drag action, unless dragging is essential — WCAG 2.5.7 Dragging Movements, new in 2.2.
- Make pointer targets at least 24x24 CSS px, or space smaller ones so 24px circles do not overlap (exceptions: equivalent control, inline text, user-agent control, essential) — WCAG 2.5.8 Target Size (Minimum), new in 2.2.
- Prefer platform touch-target sizes where they apply: 44x44pt on iOS (Apple HIG), 48x48dp with 8dp spacing on Android (Google) — larger than the WCAG floor and easier for everyone.

Understandable
- Put repeated help (contact, chat, FAQ link) in the same relative place on every page — WCAG 3.2.6 Consistent Help (A), new in 2.2.
- Do not make users re-enter information already given in the same process; auto-fill it or let them select it — WCAG 3.3.7 Redundant Entry (A), new in 2.2.
- Do not require a cognitive test (memorising, transcribing, puzzles) to log in; allow password managers and paste — WCAG 3.3.8 Accessible Authentication (Minimum), new in 2.2.
- Label inputs and identify errors in text with suggestions — WCAG 3.3.1, 3.3.2, 3.3.3.

Robust
- Give custom controls a correct name, role and value — WCAG 4.1.2. (4.1.1 Parsing was removed in 2.2.)

## ARIA

- Use native HTML elements before ARIA — the first rule of ARIA use (W3C "Using ARIA"; that note was discontinued Feb 2026 and points to the APG).
- Remember "No ARIA is better than bad ARIA" — APG; wrong ARIA can badly break screen-reader experience.
- Treat a role as a promise: if you add role="button", add its keyboard behaviour too — ARIA changes semantics, not behaviour (APG).
- Never put aria-hidden="true" or role="presentation" on focusable elements — users land on nothing.
- Test with the browser and assistive-technology pairs your audience uses — APG.

## Motion and media

- Respect reduced-motion settings (prefers-reduced-motion, iOS Reduce Motion); replace slides and zooms with fades — Apple HIG, web.dev.
- Avoid fast flashing and blinking content — seizure risk (WCAG 2.3.1; Apple HIG).
- Do not autoplay audio or video without stop controls — Apple HIG; WCAG 1.4.2.

## Responsive design (MDN)

- Always include `<meta name="viewport" content="width=device-width">` — otherwise mobile browsers render a zoomed-out desktop layout.
- Design mobile first: start with one column, add layout at wider breakpoints — simplest base, progressive enhancement.
- Use flexible layouts (flexbox, grid with fr units) rather than fixed widths — no need to target every device size.
- Set `max-width: 100%` on img, picture and video; use srcset/sizes or picture for bandwidth and cropping — media never overflows.
- Set breakpoints in relative units, where the content breaks, not by device — MDN.
- Never size text with viewport units alone; combine with rem (e.g. calc(1.5rem + 4vw)) — keeps user zoom working.

## Performance as UX (web.dev Core Web Vitals)

- Keep LCP at 2.5 s or less (poor above 4.0 s) — loading speed of main content.
- Keep INP at 200 ms or less (poor above 500 ms) — responsiveness to every interaction; INP replaced FID in 2024.
- Keep CLS at 0.1 or less (poor above 0.25) — visual stability.
- Judge each metric at the 75th percentile of real page loads, split by mobile and desktop — how pass/fail is defined.
- Give images and video known dimensions and reserve space for ads, embeds and late content — unknown sizes are a top cause of layout shift.
- Animate with transform rather than width, height or position — avoids layout shifts.
- Show a loading indicator and reserve space at once for user-triggered loads — feedback without jumps.

## Design systems and platform conventions

- Follow the platform's conventions (Material 3 on Android, Apple HIG on Apple platforms) — consistency and standards (heuristic 4).
- Prefer system or design-system colours with built-in accessible variants (Apple system colours; Material accessible tonal palettes) — contrast and dark mode handled by default.
- Check contrast in both light and dark themes — Apple HIG.
- Support user text scaling (Dynamic Type on Apple, sp units on Android, rem on web) and let layouts adapt — Apple asks for at least 200% enlargement.
- Store colours, type, spacing and radii as named design tokens, one source of truth — the W3C Design Tokens Community Group format reached its first stable version (2025.10, Oct 2025); it is a community report, not a W3C Standard.
- Keep it proportionate: a small site needs a few tokens and reusable components, not a full design-system programme.

## Changed since last refresh

First version of this file (no previous refresh).
Notable: WCAG 3.0 Working Draft updated Sept 2026 (still years from Recommendation; does not replace WCAG 2); W3C "Using ARIA" note discontinued Feb 2026 in favour of the APG; Apple HIG accessibility page last changed June 2025.

## Sources

Primary:
- https://www.w3.org/TR/WCAG22/ (fetched 2026-11-27)
- https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/ (fetched 2026-11-27)
- https://www.w3.org/WAI/WCAG3 (fetched 2026-11-27)
- https://www.w3.org/WAI/ARIA/apg/practices/read-me-first/ (fetched 2026-11-27)
- https://www.w3.org/TR/using-aria/ (fetched 2026-11-27)
- https://www.nngroup.com/articles/ten-usability-heuristics/ (fetched 2026-11-27)
- https://web.dev/articles/vitals (fetched 2026-11-27)
- https://web.dev/articles/lcp (fetched 2026-11-27)
- https://web.dev/articles/inp (fetched 2026-11-27)
- https://web.dev/articles/cls (fetched 2026-11-27)
- https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/CSS_layout/Responsive_Design (fetched 2026-11-27)
- https://developer.apple.com/design/human-interface-guidelines/accessibility (fetched 2026-11-27, via its JSON data endpoint)
- https://developer.android.com/design/ui/mobile/guides/foundations/accessibility (fetched 2026-11-27; Material 3 guidance as applied on Android)
- https://support.google.com/accessibility/android/answer/7101858 (fetched 2026-11-27)
- https://www.w3.org/community/design-tokens/2025/10/28/design-tokens-specification-reaches-first-stable-version/ (search result only, fetched 2026-11-27)

Gap: m3.material.io pages render by script and returned no text, so Material 3 points come from Google's Android design and accessibility pages above.

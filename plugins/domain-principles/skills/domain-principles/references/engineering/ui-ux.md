Last refreshed: 2026-12-12

Seats: NN/g; W3C WAI; GDS

# UI and UX design principles

Scope: the design of screens, pages and flows: usability, visual hierarchy, forms and errors, accessibility, motion, responsive and robust front ends, speed and feedback, research and testing, and design systems. Scale it to the project: a small site needs the WCAG AA checks, plain words, clear forms and a few people watched using it, not a design-system programme. The seats are the Nielsen Norman Group (NN/g, its articles), the W3C Web Accessibility Initiative (W3C WAI: WCAG 2.2, its Understanding documents, the ARIA Authoring Practices Guide and its tips pages) and the UK Government Digital Service (GDS: the GOV.UK Service Manual, the Government Design Principles and the GOV.UK Design System). Each point ends with who holds it: two or more seats make a rule; one witness is marked; a WCAG requirement is W3C's to settle and is marked as its platform fact, since GDS only repeats it. Standards status: WCAG 2.2 is the current W3C Recommendation (12 Dec 2024); WCAG 3 is an incomplete draft, not expected to be a standard for a few more years, and will not supersede WCAG 2 (platform: W3C).

## Usability heuristics
- Keep users told what is happening, with feedback for every action as soon as possible. Reason: people learn the outcome of what they did and trust what they can predict. (NN/g, W3C WAI)
- Use the users' own words and real-world order, not internal jargon. Reason: terms clear to the team are often unclear to users. (NN/g, GDS)
- Give a clear way to go back, cancel or undo, and never break the browser's back button. Reason: people make mistakes and must not be trapped by them. (NN/g, GDS)
- Keep words, controls and behaviour the same within the product and with common conventions. Reason: people bring what they learned elsewhere, and each difference must be learned. (NN/g, GDS)
- Prevent errors before handling them: good defaults, constraints, and questions designed so they are hard to get wrong. Reason: the error that never happens costs nothing to recover from. (NN/g, GDS)
- Keep needed options and information visible, so users recognise rather than recall. Reason: short-term memory is small, and recognising takes less effort than recalling. (NN/g, W3C WAI)
- Offer shortcuts for frequent users without burdening new ones. Reason: one design then serves both. (one witness: NN/g)
- Cut what is irrelevant or rarely needed; if the interface needs explaining, fix it, and put any help in context, short and task-focused. Reason: every extra element competes with what matters, and few read help. (NN/g, GDS)

## Visual hierarchy and layout
- Make the most important content and the one main action the most prominent, using few sizes and colours drawn from a set scale. Reason: when everything stands out, nothing does, and users do not know what to do next. (NN/g, GDS)
- Group related items with space and headings, and separate unrelated ones. Reason: structure is seen before words are read. (NN/g, W3C WAI)
- Never convey meaning by colour alone, and never refer to things only by colour, shape, size or place ("the green button"). Reason: not everyone sees colour or the layout the same way. (NN/g, W3C WAI, GDS)
- Give links and controls distinct, consistent styles for rest, hover and focus, so they look like what they are. Reason: users must see what they can act on. (NN/g, W3C WAI)
- Keep lines of body text to about 75 characters. Reason: long lines are hard to read on wide screens. (one witness: GDS)

## Forms and errors
- Ask only what you need, and know why you ask each question; cut every field you can. Reason: each question costs the user effort and lowers completion. (NN/g, GDS)
- Start with one thing per page, and merge pages only when research shows it helps. Reason: users focus on one question, recover from errors more easily, and the page works on a phone. (one witness: GDS)
- Give every field a visible label beside it, and put hints outside the field, not in placeholder text. Reason: placeholders vanish, strain memory and are read unreliably by screen readers. (NN/g, W3C WAI)
- Mark optional fields "(optional)" rather than marking required ones (see Rulings). Reason: users then know what they may skip without decoding symbols. (NN/g, GDS)
- State format rules before entry, and accept answers in any unambiguous format, ignoring stray spaces and punctuation. Reason: hidden or rigid rules set users up to fail. (NN/g, W3C WAI, GDS)
- Validate when the user submits, not when they leave a field; add live validation only where research shows it helps (see Rulings). Reason: flagging errors too early is hostile and hurts slower typists. (NN/g, GDS)
- On error, keep everything the user entered and show the message next to the field it concerns. Reason: users can see what went wrong and fix it without retyping. (NN/g, GDS)
- Also show an error summary at the top that links to each field, move focus to it, and add "Error: " to the page title. Reason: screen-reader and keyboard users learn of the errors at once. (one witness: GDS)
- Write error messages in plain words that say what went wrong and how to fix it, without blame, jargon, codes or humour. Reason: a stressed user needs the fix, not a mood. (NN/g, GDS)
- Label buttons with the action they perform ("Delete file", "Save and continue"), and confirm only actions that are serious and hard to undo; offer undo where you can. Reason: users know what will happen, and routine confirmations are clicked through. (NN/g, GDS)
- Avoid reset or clear buttons. Reason: accidental loss outweighs the rare need to start over. (one witness: NN/g)
- Avoid CAPTCHAs; use rate limits, honeypots or monitoring, and if one is unavoidable, give accessible alternatives. Reason: CAPTCHAs shut out many people, disabled people most. (W3C WAI, GDS)

## Accessibility: WCAG 2.2 Level AA essentials
- Meet WCAG 2.2 Level AA as the floor, and also test with disabled people, since conformance alone misses real problems. Reason: the standard is the minimum, and people find what checklists do not. (W3C WAI, GDS)
- Keep text contrast at 4.5:1 or more (3:1 for large text), and component boundaries, states and needed graphics at 3:1 (1.4.3, 1.4.11). (platform: W3C)
- Give every meaningful image a text alternative and mark decorative images as decorative (1.1.1). (platform: W3C)
- Let text resize to 200% without loss (1.4.4), reflow at 320 CSS px wide with no two-way scrolling (1.4.10), and survive user text spacing of 1.5 line height, 2 paragraph, 0.12 letter and 0.16 word spacing times the font size (1.4.12). (platform: W3C)
- Make everything work by keyboard with no traps, keep focus visible, and never let sticky headers, banners or overlays wholly hide the focused element (2.1.1, 2.1.2, 2.4.7, and 2.4.11 new in 2.2). (platform: W3C)
- Give a single-pointer way to do anything done by dragging, unless dragging is essential (2.5.7, new in 2.2). (platform: W3C)
- Make pointer targets at least 24 by 24 CSS px, or space smaller ones so 24 px circles do not overlap; exceptions: equivalent control, inline text, user-agent control, essential (2.5.8, new in 2.2). (platform: W3C)
- Make frequent, primary or hard-to-undo targets bigger than that floor: about 1 cm square on touch screens, 44 by 44 CSS px at WCAG AAA (2.5.5). Reason: small targets are slow to hit and cause wrong taps. (NN/g, W3C WAI)
- Keep repeated help (contact details, chat, self-help) in the same relative order on every page, and do not make users re-enter information given earlier in the same process; fill it in or offer it to select (3.2.6 and 3.3.7, new in 2.2). (platform: W3C)
- Do not require a memory or puzzle test to log in unless an alternative or aid exists; let password managers fill and allow paste (3.3.8, new in 2.2). (platform: W3C)
- Label inputs, identify errors in text with suggestions, give custom controls a correct name, role and value, and expose status messages without moving focus (3.3.1, 3.3.2, 3.3.3, 4.1.2, 4.1.3); 4.1.1 Parsing is removed in 2.2. (platform: W3C)

## ARIA
- Use native HTML elements (a button, not a div) before ARIA. Reason: native elements bring their keyboard behaviour and semantics for free. (W3C WAI, GDS)
- No ARIA is better than bad ARIA. Reason: wrong ARIA misrepresents the page to screen-reader users and can make the service unusable. (W3C WAI, GDS)
- Treat a role as a promise: add the keyboard behaviour it implies, and update states such as aria-expanded in script as the widget changes. Reason: ARIA changes what is announced, not how the element behaves. (W3C WAI, GDS)
- Test with the browser and assistive-technology pairs your users have. Reason: support for ARIA varies between them. (W3C WAI, GDS)

## Motion and media
- Use animation sparingly, only where it explains a change; avoid motion that pulls the eye from the task. Reason: needless motion distracts, wastes time and can make some people ill. (NN/g, W3C WAI)
- Keep animations the user triggers fast, and let things that appear on their own fade in slowly without moving. Reason: movement in the periphery grabs attention; slow fades do not. (one witness: NN/g)
- Let users turn off non-essential motion triggered by interaction, for example by honouring the system's reduce-motion setting (2.3.3, AAA). (platform: W3C)
- Nothing may flash more than three times a second above the thresholds; give a way to pause, stop or hide moving content that runs over five seconds, and to stop or quieten audio that plays over three (2.3.1, 2.2.2, 1.4.2). (platform: W3C)

## Responsive and robust front ends
- Build one responsive site that adapts to screen size, zoom and orientation; build a native app only with evidence that the web cannot meet the need. Reason: nothing must be downloaded, and one codebase is cheaper to keep. (W3C WAI, GDS)
- Start with a single-column small-screen layout, then design each wider layout for itself, for screen sizes rather than particular devices; do not carry hidden menus and search icons to desktop. Reason: a design moved unchanged to another platform serves it badly. (NN/g, GDS)
- Build with progressive enhancement: the core task works in HTML, and CSS and JavaScript only enhance it. Reason: CSS and JavaScript fail to load for many reasons, and HTML tolerates faults. (W3C WAI, GDS)
- Do not build a service as a single-page application. Reason: it breaks focus handling, back and forward, and recovery from network errors. (one witness: GDS)
- Set type in relative units (rem or em). Reason: text then scales with the user's settings and zoom. (one witness: GDS)
- Test in the browsers and devices your analytics show users have, older and slower ones included, against a performance budget set early; revisit both as use changes. Reason: slow or broken pages exclude people with cheap devices, small data plans or poor signal. (one witness: GDS)

## Speed and feedback
- Respond within 0.1 s for direct manipulation, show a working indicator after 1 s, and past 10 s show a percent-done indicator and a way to stop. Reason: these are the limits of feeling in control, of unbroken thought, and of attention. (one witness: NN/g)
- Show at once that a click was received, and guard against double submission in the interface and on the server, not by warnings. Reason: without feedback users click again and send things twice. (NN/g, GDS)

## Research and testing
- Start from user needs found by research, and watch real or likely users attempt realistic tasks, thinking aloud, with neutral instructions that do not give the answer away. Reason: no designer can reliably predict how people will use a design. (NN/g, GDS)
- Test with about five users per round for each distinct user group, in several small rounds, fixing between them. Reason: five find most problems, and each redesign needs testing again. (one witness: NN/g)
- Include disabled people and assistive-technology users in research and testing, on their own devices where possible. Reason: they find problems other participants do not. (NN/g, W3C WAI, GDS)
- Check accessibility from the first designs and with every new feature, using both automated tools and manual checks. Reason: automated tools miss issues, and checks made throughout find more than one at the end. (W3C WAI, GDS)

## Design systems and platform conventions
- Follow the platform's and the web's conventions, and break one only when the gain is worth the extra learning. Reason: users expect what they know from elsewhere. (NN/g, GDS)
- Use existing tested patterns and components before inventing new ones, and contribute back what you change; store colours, type and spacing as named tokens, referred to by name, not raw value. Reason: you avoid repeating others' work and mistakes, and one change reaches everywhere. (NN/g, GDS)
- Build accessible colour pairs, focus states and component behaviour into the system, and document what the team using it must still do. Reason: a system cannot make a product accessible alone, and teams assume it has. (NN/g, GDS)

## Reducing cost without losing quality
- Adopt or adapt an existing design system and its components; build your own only for needs it cannot meet, and skip a full system for a prototype or one-off. Reason: the tested parts are free, and a system pays only over years of repeated work. (NN/g, GDS)
- Test cheap prototypes with a few users in small rounds before building, and discard what fails. Reason: a three-day study finds most problems at a fraction of a large study's cost. (NN/g, GDS)
- Find accessibility problems in design and as you build, not at the final audit. Reason: early checks find more, and problems cost less to fix before the code is set. (W3C WAI, GDS)

## Rulings
- Marking fields: GDS says mark optional fields and never mark required ones with asterisks, and NN/g says label optional fields; a W3C WAI tip shows an asterisk with colour for required fields. Ruled: mark optional fields; the W3C point that colour must not stand alone still holds. Ground: step 3, two against one.
- Live validation: NN/g allows real-time checks for error-prone fields; GDS allows them only where research shows they help. Ruled: validate on submit, and add live checks only where evidence shows the field is error-prone. Ground: step 3, both seats hold this core once read in context.
- Whole-service failure: NN/g allows a novel or playful message when the system is down; GDS says to say sorry plainly, as people use services under stress. Ruled: a plain apology and what to do next. Ground: step 4, the lower cost that still meets the bar.
- Small screens first: GDS says design for small screens first; NN/g warns that porting a mobile design to desktop hurts it. Ruled: start small, then design each width for itself. Ground: the seats agree once read in context, so the earlier steps leave no conflict.

## Changed since last refresh
- Rebuilt on three seats chosen by an agent, none locked: NN/g, W3C WAI and GDS. Every point names who holds it; WCAG requirements are marked as W3C's platform facts, since GDS only repeats them. Challenge (GDS against Apple's Human Interface Guidelines): Scripture, GDS; Fruit, GDS; Reasons, GDS. GDS stays.
- Headings renamed: "Usability heuristics (Nielsen Norman Group, 10 heuristics)" is now "Usability heuristics"; "Responsive design (MDN)" is now "Responsive and robust front ends"; "Performance as UX (web.dev Core Web Vitals)" is now "Speed and feedback". New: "Forms and errors", "Research and testing", "Reducing cost without losing quality", "Rulings".
- Dropped, as no seat holds them and their sources are not seats (web.dev and MDN were also refused this session): the Core Web Vitals thresholds and the 75th-percentile rule, reserving space for late content, animating with transform, the viewport meta tag, flexible layout units, responsive images, relative breakpoints, and viewport text units. Also dropped: the Apple and Android type and touch-target sizes (replaced by NN/g's 1 cm and WCAG's 44 px), checking contrast in dark themes (Apple only), the Design Tokens Community Group fact (not the seat, and read only as a search result), and the rule against aria-hidden on focusable elements (rests only on a W3C note now discontinued and not to be cited as current).

## Sources
1. https://www.nngroup.com/articles/ten-usability-heuristics/ (fetched 2026-12-12)
2. https://www.nngroup.com/articles/visual-hierarchy-ux-definition/ (fetched 2026-12-12)
3. https://www.nngroup.com/articles/error-message-guidelines/ (fetched 2026-12-12)
4. https://www.nngroup.com/articles/response-times-3-important-limits/ (fetched 2026-12-12)
5. https://www.nngroup.com/articles/touch-target-size/ (fetched 2026-12-12)
6. https://www.nngroup.com/articles/confirmation-dialog/ (fetched 2026-12-12)
7. https://www.nngroup.com/articles/animation-usability/ (fetched 2026-12-12)
8. https://www.nngroup.com/articles/usability-testing-101/ (fetched 2026-12-12)
9. https://www.nngroup.com/articles/why-you-only-need-to-test-with-5-users/ (fetched 2026-12-12)
10. https://www.nngroup.com/articles/consistency-and-standards/ (fetched 2026-12-12)
11. https://www.nngroup.com/articles/form-design-placeholders/ (fetched 2026-12-12)
12. https://www.nngroup.com/articles/web-form-design/ (fetched 2026-12-12)
13. https://www.nngroup.com/articles/design-systems-101/ (fetched 2026-12-12)
14. https://www.nngroup.com/articles/mobile-first-not-mobile-only/ (fetched 2026-12-12)
15. https://www.nngroup.com/articles/progress-indicators/ (fetched 2026-12-12)
16. https://www.w3.org/TR/WCAG22/ (fetched 2026-12-12)
17. https://www.w3.org/WAI/standards-guidelines/wcag/wcag3-intro/ (fetched 2026-12-12)
18. https://www.w3.org/WAI/ARIA/apg/practices/read-me-first/ (fetched 2026-12-12)
19. https://www.w3.org/WAI/tips/designing/ (fetched 2026-12-12)
20. https://www.w3.org/WAI/tips/developing/ (fetched 2026-12-12)
21. https://www.w3.org/WAI/test-evaluate/involving-users/ (fetched 2026-12-12)
22. https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html (fetched 2026-12-12)
23. https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html (fetched 2026-12-12)
24. https://www.gov.uk/guidance/government-design-principles (fetched 2026-12-12)
25. https://www.gov.uk/service-manual/design/writing-for-user-interfaces (fetched 2026-12-12)
26. https://www.gov.uk/service-manual/design/form-structure (fetched 2026-12-12)
27. https://www.gov.uk/service-manual/design/making-prototypes (fetched 2026-12-12)
28. https://www.gov.uk/service-manual/design/using-adapting-and-creating-patterns (fetched 2026-12-12)
29. https://www.gov.uk/service-manual/helping-people-to-use-your-service/making-your-service-accessible-an-introduction (fetched 2026-12-12)
30. https://www.gov.uk/service-manual/helping-people-to-use-your-service/testing-for-accessibility (fetched 2026-12-12)
31. https://www.gov.uk/service-manual/technology/accessibility-for-developers-an-introduction (fetched 2026-12-12)
32. https://www.gov.uk/service-manual/technology/designing-for-different-browsers-and-devices (fetched 2026-12-12)
33. https://www.gov.uk/service-manual/technology/how-to-test-frontend-performance (fetched 2026-12-12)
34. https://www.gov.uk/service-manual/technology/using-progressive-enhancement (fetched 2026-12-12)
35. https://www.gov.uk/service-manual/technology/using-captchas (fetched 2026-12-12)
36. https://www.gov.uk/service-manual/technology/working-with-mobile-technology (fetched 2026-12-12)
37. https://www.gov.uk/service-manual/user-research/using-moderated-usability-testing (fetched 2026-12-12)
38. https://design-system.service.gov.uk/patterns/validation/ (fetched 2026-12-12)
39. https://design-system.service.gov.uk/components/error-message/ (fetched 2026-12-12)
40. https://design-system.service.gov.uk/patterns/question-pages/ (fetched 2026-12-12)
41. https://design-system.service.gov.uk/components/button/ (fetched 2026-12-12)
42. https://design-system.service.gov.uk/styles/colour/ (fetched 2026-12-12)
43. https://design-system.service.gov.uk/styles/type-scale/ (fetched 2026-12-12)
44. https://design-system.service.gov.uk/styles/layout/ (fetched 2026-12-12)
45. https://design-system.service.gov.uk/get-started/focus-states/ (fetched 2026-12-12)

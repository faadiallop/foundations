Last refreshed: 2026-12-12

Seats: Google; Microsoft; Diátaxis
Locked: Google; Microsoft

# Technical writing and documentation principles

Scope: writing and organising technical documentation: tutorials, how-to guides, reference, conceptual pages, procedures, code samples and the words in them. Scale it to the work: a short README needs a stated purpose, plain sentences and tested steps, not a full documentation set. The seats are Google (its developer documentation style guide and its Technical Writing courses), Microsoft (the Microsoft Writing Style Guide) and Diátaxis (Daniele Procida's framework). The owner chose Google and Microsoft and they are locked; Diátaxis was chosen by an agent and is open to challenge. Each point ends with who holds it: two or more seats make a rule; a point one seat holds is marked as one witness and gives way to a two-seat point or a ruling. What a document says of God, man or the world is judged by Scripture, not by this file.

## Know the reader and the purpose
- Name the audience before writing: their role, what they already know, and what they must know or do after reading. Reason: good documentation is what the reader needs minus what they already know. (Google, Microsoft)
- Address the reader as "you", and use the imperative for what they must do. Reason: second person keeps the focus on the reader and makes clear who acts. (Google, Microsoft)
- Open a page by saying what it covers, and put the key point first. Reason: many readers read only the start. (Google, Microsoft, Diátaxis)
- Define a term the reader may not know on first use, and spell out an abbreviation the first time. Reason: experts forget what newcomers do not know. (Google, Microsoft)
- Write for a global audience: avoid idioms, slang, culture-bound references and seasons. Reason: many readers use translation or read English as a second language. (Google, Microsoft)
- Write accessibly: do not rely on colour or position alone, and make every procedure doable by keyboard alone. Reason: many readers use screen readers or other assistive technology. (Google, Microsoft)

## Structure documentation by need
- Decide which kind of page you are writing before you write it: tutorial, how-to guide, reference or conceptual explanation. Reason: each kind serves a different need and is written differently. (Diátaxis, Google)
- Write a tutorial as a lesson for a reader learning a skill, who learns by doing. (Diátaxis, Microsoft)
- Write a how-to guide as directions to a real-world goal for a reader who already has the skill, and address the goal, not the tool's motions. (one witness: Diátaxis)
- Write reference as plain, consistent description of the machinery, with examples of use; order it like the thing it describes. Reason: reference is consulted while working, so it must be where the reader expects it. (Diátaxis, Microsoft)
- Write explanation to answer "why": context, history, design choices and alternatives, bounded to one topic; and keep the four kinds from blurring into one another (see Rulings). Reason: a blurred page meets neither need. (one witness: Diátaxis)
- Title a page by its primary purpose: a task page by the task, a concept page by its subject (see Rulings). (Google, Microsoft, Diátaxis)
- Put prerequisites, setup and requirements before the steps that depend on them. Reason: readers prepare better when they know ahead of time what is needed. (Google, Microsoft)

## Tutorials
- Give a visible result at every step, and show the expected output. Reason: the reader checks each result against it. (Diátaxis, Google, Microsoft)
- Keep explanation in a tutorial to a sentence, and link to the full explanation (see Rulings). Reason: explanation breaks the learner's attention. (one witness: Diátaxis)
- Tell the learner at the start what they will make, give one path without options, and make it work for every user every time, finding its gaps by watching real users follow it. Reason: the learner needs one sure path to success. (one witness: Diátaxis)

## Lead with what matters
- Put the most important information first in a page, a paragraph and a sentence, and front-load keywords. Reason: readers scan. (Microsoft, Google)
- Give readers just enough to decide and act, make next steps obvious, and prune every word that adds nothing. (Microsoft, Google)
- Focus each paragraph on one idea, stated in its first sentence, and keep paragraphs short. (Google, Microsoft)
- Give brief help on the page, such as a definition or a short reason, and link for depth (see Rulings). (Google, Diátaxis)
- Document what the product does now: do not pre-announce features, and avoid "new", "currently" and "soon". Reason: such words date and need upkeep. (one witness: Google)

## Sentences and words
- Use active voice so the actor is clear; use passive only to stress the receiver of the action or to avoid blaming the reader. (Google, Microsoft)
- Use present tense for general behaviour; use "will" only for something that happens later. (Google, Microsoft)
- Keep sentences short, one idea each, and turn a long series into a list; use strong, specific verbs and short, common words, and cut "there is", "there are" and needless "you can". (Google, Microsoft)
- Use one term for one concept throughout. Reason: a synonym makes the reader look for a difference. (Google, Microsoft)
- Avoid jargon a reader may not share, and cut vague words such as "simply", "easily" and "quickly". Reason: what is plain or easy for the writer may not be for the reader. (Google, Microsoft)
- Use common contractions, not unusual ones. Reason: a friendlier tone, and "don't" is harder to misread than "do not" when scanning. (Google, Microsoft)
- Keep the tone conversational and respectful, without slang; read the draft aloud to find awkward lines. (Google, Microsoft)
- Keep the small words that prevent ambiguity, such as "that" and "the", and replace a pronoun whose noun is unclear. Reason: they help readers and translators. (Google, Microsoft)
- State a condition or goal before the instruction ("If X, do Y"; "To do X, do Y"). Reason: the reader can skip what does not apply. (Google, Diátaxis)
- In an error message, say what went wrong and how to fix it, without blaming the reader. (Google, Microsoft)

## Procedures
- Use a numbered list for steps, one action per step (small actions in the same place may share one), and introduce it with a sentence only when that adds context beyond the heading. (Google, Microsoft)
- Write each step as a complete sentence that starts with an imperative verb, in parallel form. (Google, Microsoft)
- Say where the action happens before the action. (Google, Microsoft)
- Give one way to do a task by default, the shortest that every reader can use, and set real alternatives apart (see Rulings). (Google, Microsoft, Diátaxis)
- Do not orient the reader by "above", "below" or "on the right"; name the element. Reason: position words fail for screen readers and in other layouts. (Google, Microsoft)
- Mark an optional step "Optional:", do not write "please" in instructions, and introduce a command by what it does, not "run the following command". (one witness: Google)

## Code samples and examples
- Make code samples correct, tested and secure, and test them again as the product changes. Reason: samples are copied into real code. (Google, Microsoft)
- Keep samples short and clear, start with the common simple case, comment what is not obvious, and list the setup a sample needs. (Google, Microsoft)
- Do not use real names, addresses or other personal data in examples. (one witness: Google)

## Formatting
- Use sentence case for titles and headings, end none with a period (Microsoft also bars a colon), put text under every heading, and skip no heading level. (Google, Microsoft)
- Use numbered lists for sequences, bulleted lists for other items and term lists for terms with definitions, and keep items parallel. (Google, Microsoft)
- Use the serial comma, put code-related text in code font, and put the names of interface elements in bold. (Google, Microsoft)
- Write link text that makes sense out of context, never "click here", and write dates with the month in words, never as an ambiguous all-number date. (Google, Microsoft)
- Give every informative image alt text, and do not carry information in an image alone. (Google, Microsoft)
- Prefer vector or high-resolution images, and use no image of text or code. (one witness: Google)

## Maintain the docs set
- Keep wording and formatting consistent across the set, backed by a style guide. Reason: patterns help readers find and read. (Google, Microsoft, Diátaxis)
- Make docs findable: use the reader's search words in titles, headings and opening sentences. (Microsoft, Diátaxis)
- Link to the most relevant heading, not only the page, and link to a procedure rather than repeat it. (one witness: Google)
- Keep docs true to the product as it changes; check a tutorial again whenever the product moves. (Google, Diátaxis)
- Have someone who did not write a draft read it before it is published. (Google, Microsoft)
- Plan a new document from its audience and goal, with an outline (see Rulings). (Google, Microsoft)
- Improve an existing set in small steps and publish each one; do not build empty sections first. (one witness: Diátaxis)

## Rulings
- Google asks writers to avoid examples that depend on a gender binary, and Microsoft asks for whatever pronouns a person prefers and for examples inclusive of every gender identity and sexual orientation. These fail, since God made man male and female from the beginning (Gen. 1:27; Gen. 5:2; Mark 10:6); the file takes none of them, nor a ban on generic "man", since Gen. 5:2 calls both "Adam". Ground: a view contradicting Scripture rightly read fails, however many seats hold it.
- Diátaxis writes tutorials in the first-person plural; Google and Microsoft address the reader as "you" and avoid "we". Ruled: address the reader as "you". Ground: step 3, two seats against one.
- Microsoft links to background rather than summarising it; Google gives a definition, a short explanation or a few steps on the page, and Diátaxis a one-line reason with a link. Ruled: brief help on the page, a link for depth. Ground: step 3, two seats against one.
- Google suggests alternating concepts and steps in a long tutorial; Diátaxis keeps explanation out of tutorials. Both give a short reason before a step and keep a page to one primary purpose; how much more to mix is not established. Ground: witness rule, rule 4.
- Task headings: Google writes "Create an instance", Microsoft "To create a heading", Diátaxis "How to integrate...". All name the task by its verb; the exact form is not established, so follow the set's own style guide. Ground: witness rule, rule 4.
- Google gives only the best way, Microsoft documents every input method, and Diátaxis lets a how-to guide fork. Read in context, all three give one main path and set alternatives apart in their own steps, tables or pages. Ground: step 3, the seats agree once read in context.
- Google and Microsoft plan a document from its audience and an outline; Diátaxis discourages top-down plans for a documentation set. They cover different work, one document and the growth of a set. Ground: the earlier steps leave no conflict.

## Changed since last refresh
- Rebuilt on three seats: Google and Microsoft, which the owner chose and locked, and Diátaxis, chosen by an agent, read 2026-12-12 from their own sites; every point names who holds it. Headings renamed: "Structure documentation by need (Diátaxis)" is now "Structure documentation by need", and "Maintain the docs set (Write the Docs principles)" is now "Maintain the docs set", since Write the Docs is not a seat. New sections: Tutorials; Code samples and examples; Rulings.
- Points from digital.gov and Write the Docs were checked against the seats' pages and kept where a seat holds them: strong verbs, short sections, skimmable pages, examples, a style guide, findability, prerequisites first, current docs and a second reader. Dropped, as no seat holds them: "incorrect docs are worse than missing docs", "cover a concept completely or not at all" (Diátaxis favours usability over completeness in a how-to guide), and "stay as DRY as you can" (replaced by Google's link-to-a-procedure point). New: audience analysis, the tutorial points, reference and explanation, keyboard-only procedures, code samples, error messages and seven rulings.
- Challenge: Microsoft against Write the Docs, held before the owner locked Microsoft; the challenger's site was refused, so no judge could find for it. Diátaxis, the one seat open to challenge, is challenged at the next refresh.

## Sources
1. https://developers.google.com/style/highlights (fetched 2026-12-12)
2. https://developers.google.com/style/tone (fetched 2026-12-12)
3. https://developers.google.com/style/voice (fetched 2026-12-12)
4. https://developers.google.com/style/tense (fetched 2026-12-12)
5. https://developers.google.com/style/person (fetched 2026-12-12)
6. https://developers.google.com/style/sentence-structure (fetched 2026-12-12)
7. https://developers.google.com/style/contractions (fetched 2026-12-12)
8. https://developers.google.com/style/procedures (fetched 2026-12-12)
9. https://developers.google.com/style/accessibility (fetched 2026-12-12)
10. https://developers.google.com/style/translation (fetched 2026-12-12)
11. https://developers.google.com/style/inclusive-documentation (fetched 2026-12-12)
12. https://developers.google.com/style/examples (fetched 2026-12-12)
13. https://developers.google.com/style/future (fetched 2026-12-12)
14. https://developers.google.com/style/timeless-documentation (fetched 2026-12-12)
15. https://developers.google.com/style/headings (fetched 2026-12-12)
16. https://developers.google.com/style/lists (fetched 2026-12-12)
17. https://developers.google.com/style/cross-references (fetched 2026-12-12)
18. https://developers.google.com/style/dates-times (fetched 2026-12-12)
19. https://developers.google.com/style/paragraph-structure (fetched 2026-12-12)
20. https://developers.google.com/tech-writing/one/audience (fetched 2026-12-12)
21. https://developers.google.com/tech-writing/one/documents (fetched 2026-12-12)
22. https://developers.google.com/tech-writing/one/words (fetched 2026-12-12)
23. https://developers.google.com/tech-writing/one/clear-sentences (fetched 2026-12-12)
24. https://developers.google.com/tech-writing/one/short-sentences (fetched 2026-12-12)
25. https://developers.google.com/tech-writing/one/paragraphs (fetched 2026-12-12)
26. https://developers.google.com/tech-writing/two/editing (fetched 2026-12-12)
27. https://developers.google.com/tech-writing/two/large-docs (fetched 2026-12-12)
28. https://developers.google.com/tech-writing/two/sample-code (fetched 2026-12-12)
29. https://learn.microsoft.com/en-us/style-guide/top-10-tips-style-voice (fetched 2026-12-12)
30. https://learn.microsoft.com/en-us/style-guide/content-planning (fetched 2026-12-12)
31. https://learn.microsoft.com/en-us/style-guide/scannable-content/ (fetched 2026-12-12)
32. https://learn.microsoft.com/en-us/style-guide/scannable-content/headings (fetched 2026-12-12)
33. https://learn.microsoft.com/en-us/style-guide/scannable-content/lists (fetched 2026-12-12)
34. https://learn.microsoft.com/en-us/style-guide/procedures-instructions/writing-step-by-step-instructions (fetched 2026-12-12)
35. https://learn.microsoft.com/en-us/style-guide/procedures-instructions/formatting-text-in-instructions (fetched 2026-12-12)
36. https://learn.microsoft.com/en-us/style-guide/word-choice/use-simple-words-concise-sentences (fetched 2026-12-12)
37. https://learn.microsoft.com/en-us/style-guide/word-choice/use-technical-terms-carefully (fetched 2026-12-12)
38. https://learn.microsoft.com/en-us/style-guide/grammar/verbs (fetched 2026-12-12)
39. https://learn.microsoft.com/en-us/style-guide/grammar/person (fetched 2026-12-12)
40. https://learn.microsoft.com/en-us/style-guide/accessibility/writing-all-abilities (fetched 2026-12-12)
41. https://learn.microsoft.com/en-us/style-guide/accessibility/alternative-text (fetched 2026-12-12)
42. https://learn.microsoft.com/en-us/style-guide/global-communications/writing-tips (fetched 2026-12-12)
43. https://learn.microsoft.com/en-us/style-guide/global-communications/time-place (fetched 2026-12-12)
44. https://learn.microsoft.com/en-us/style-guide/bias-free-communication (fetched 2026-12-12)
45. https://learn.microsoft.com/en-us/style-guide/developer-content/reference-documentation (fetched 2026-12-12)
46. https://learn.microsoft.com/en-us/style-guide/developer-content/code-examples (fetched 2026-12-12)
47. https://learn.microsoft.com/en-us/style-guide/search-writing (fetched 2026-12-12)
48. https://learn.microsoft.com/en-us/style-guide/final-publishing-review (fetched 2026-12-12)
49. https://diataxis.fr/tutorials/ (fetched 2026-12-12)
50. https://diataxis.fr/how-to-guides/ (fetched 2026-12-12)
51. https://diataxis.fr/reference/ (fetched 2026-12-12)
52. https://diataxis.fr/explanation/ (fetched 2026-12-12)
53. https://diataxis.fr/map/ (fetched 2026-12-12)
54. https://diataxis.fr/how-to-use-diataxis/ (fetched 2026-12-12)
55. https://diataxis.fr/tutorials-how-to/ (fetched 2026-12-12)

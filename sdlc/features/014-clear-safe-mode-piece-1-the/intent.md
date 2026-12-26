<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#piece-1@73a7d96 -->
# Intent: Safe Mode story banner

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Viewers of Safe Mode cannot tell at a glance which news story the episode is about or where it came from; for most of the set the stage shows a generic Safe Mode plate. The script model also has no explicit rule for the logline that would carry that story, so it can produce a line that is too long, names Norbert, or has no known source. That costs clarity and stops the episode from reading as a news show.

## Outcome
Every Safe Mode episode has a story banner at the top through the set, except while a hook is up. The banner comes from the script's logline and shows the source and one plain sentence of the news. Loglines that cannot make a valid banner are refused with specific, actionable sentences; old episodes keep their current Safe Mode plate, and the pilot demonstrates the banner. The change is confined to `shows/tech-daily/` and the pilot copy in `docs/safe-mode/pilot/`, with no engine or workflow changes.

## Done when
- `banner` accepts only `<source>: <sentence>`, where the source is one of Ars Technica, TechCrunch or Hacker News and the sentence is 1–120 letters; a missing source, an unknown source, and a 121-letter sentence produce no banner, with tests for each case.
- `checks.problems` gives one corrective sentence for each new refusal: a logline not starting with an allowed source from the facts plus a colon and space, a sentence over 120 letters with its length, and any logline containing the word “Norbert”.
- During playback, the story band appears at the top after the hook in every segment, with a cream strip, an amber block containing “The story” and the source, and the sentence in ink; an old long/Norbert logline or no logline still shows the Safe Mode plate, and the hook band and end card are unchanged.
- A 120-letter sentence of “W”s and an ordinary 120-letter sentence stay inside the strip and off the amber block.
- The pilot script in both copies changes only its logline to `Ars Technica: Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.` and shows the banner; the prompt rule and README describe the banner as the logline; `ruff check shows` is clean; no other committed episode changes.
- The existing tests still pass.

## Not in scope
The other show under `shows/`, the engine, the workflows, the voice, the cards, new news sources, and reading an article's page are out of scope. No new script field is added, and no committed episode changes except the pilot.

## Open questions
None.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/safe-mode-clear.md#rules-for-every-piece`
- `docs/safe-mode-clear.md#facts-the-plan-must-not-guess`
- `docs/safe-mode-clear.md#piece-1`


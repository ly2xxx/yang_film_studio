# Bounce Back fixes: status

Design: [`docs/bounce-back-fixes.md`](../../docs/bounce-back-fixes.md) · Base branch: `main` · State: complete

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: The run always finishes or says why | `001-bounce-back-fixes-piece-1-the` | [29](https://github.com/ly2xxx/yang_film_studio/issues/29) | [32](https://github.com/ly2xxx/yang_film_studio/pull/32) | merged |
| 2: Checks that catch what the model invents | `002-bounce-back-fixes-piece-2-checks` | [34](https://github.com/ly2xxx/yang_film_studio/issues/34) | [39](https://github.com/ly2xxx/yang_film_studio/pull/39) | merged |
| 3: The right stories | `003-bounce-back-fixes-piece-3-the` | [41](https://github.com/ly2xxx/yang_film_studio/issues/41) | [46](https://github.com/ly2xxx/yang_film_studio/pull/46) | merged |
| 4: Cards and pages that hold their text | `004-bounce-back-fixes-piece-4-cards` | [48](https://github.com/ly2xxx/yang_film_studio/issues/48) | [53](https://github.com/ly2xxx/yang_film_studio/pull/53) | merged |
| 5: Voice, pinned downloads and linters | `005-bounce-back-fixes-piece-5-voice` | [58](https://github.com/ly2xxx/yang_film_studio/issues/58) | [63](https://github.com/ly2xxx/yang_film_studio/pull/63) | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

All five pieces are merged. Nothing is left to start.

## Deviations and follow-ups
- **Piece 1:** the plan named `gh issue create --json`, which `gh` does not have; the step kept its `gh api` command. To see on GitHub: the first run that closes an older topics issue, and a pick made while another runs.
- **Piece 2:** the old word reader was extended instead of replaced, because the plan's recipe read "nineteen thirty-six" as 55; spoken decimals are read as one number; a line without a `beat` is allowed. To see in a real run: how often the stricter number check sends a set back.
- **After piece 2:** a second QA run found that clock times such as 凌晨三点一个人 were read as decimals, "half a million" as a million, and that a card type sent as a list stopped the check. Fixed in a pull request of its own, outside the pieces.
- **Piece 3:** the plan guessed some shapes wrong (`mentions` counts per team, a gathered story has `title` and `summary`, not `recap_title` and `recap`), so the code was followed; the phrase list also takes "center court" and "3-point shooting". The review raised three possible faults in the merge and the done list; each was checked against the code and is not one.
- **Piece 4:** three more cuts were found by drawing the longest text allowed and fixed with it (five large list items, a long item in capitals, a fourth label line). The review led to one fix: the captions counted "Šeško" as four words with its accents and one without, so they drifted from the voice. The design's split was kept: the two `main` functions simplify the letters, not `build_pdf`.
- **Piece 5:** the plan also spelled a lone capital A as "eigh", which would have turned "A vending machine" into "AY vending machine"; the design does not ask for it, so it was left out, and the review marks that behaviour as not met. The review led to one fix: "NBA's" was read as one word. To see on GitHub: the first daily run with the pinned actions.

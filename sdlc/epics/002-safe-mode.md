# Safe Mode: status

Design: [`docs/safe-mode.md`](../../docs/safe-mode.md) · Base branch: `main` · State: in progress

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Topics from the tech feeds | `006-safe-mode-piece-1-topics-from` | [68](https://github.com/ly2xxx/yang_film_studio/issues/68) | [74](https://github.com/ly2xxx/yang_film_studio/pull/74) | merged |
| 2: Norbert's sets | `007-safe-mode-piece-2-norbert-s` | [79](https://github.com/ly2xxx/yang_film_studio/issues/79) | [87](https://github.com/ly2xxx/yang_film_studio/pull/87) | merged |
| 3: The stage and the script book | `008-safe-mode-piece-3-the-stage` | [91](https://github.com/ly2xxx/yang_film_studio/issues/91) | [96](https://github.com/ly2xxx/yang_film_studio/pull/96) | merged |
| 4: Voice and video | | | | planned |
| 5: The daily run | | | | planned |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

Start piece 4.

## Deviations and follow-ups

- **Piece 1:** `UNSAFE` is not the plan's word list: company lawsuits, free trials and minor updates stay, and more words about crime and politics go. The model's own choice of stories is untested until a run has the key. Follow-ups from the review, for piece 5: "kills" also drops harmless headlines ("Update kills battery life"); one odd Ars Technica or TechCrunch item can lose its whole feed; `pick` shows a traceback when its file or folder is missing; the issue does not say when the list was made without the model.
- **Piece 2:** Planned twice: [81](https://github.com/ly2xxx/yang_film_studio/issues/81) is the revision that was built. `timeline` gives the line itself, as the design asks, where the plan gave positions; `end_card` must be a list; the producer's note reaches the model; invented decimals under 3 are refused. The model's own writing is untested until a run has the key. Follow-up from the review, for piece 5: a mistake in building the prompt would be reported as "the model did not answer".
- **Piece 3:** The PDF is made with reportlab, so its words can be searched and copied, where the plan drew whole pages as pictures. Norbert sways up to 6 pixels round his spot and moves from mood to mood, as the design asks; the generated spec wanted him still. On a laugh the rack lights blink twice a second and no faster, because faster flashing can harm some viewers. Emoji are left out of every picture. The sample book is not committed.

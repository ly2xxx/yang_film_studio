# Safe Mode: status

Design: [`docs/safe-mode.md`](../../docs/safe-mode.md) · Base branch: `main` · State: complete

| Piece | Feature | Issue | Pull request | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1: Topics from the tech feeds | `006-safe-mode-piece-1-topics-from` | [68](https://github.com/ly2xxx/yang_film_studio/issues/68) | [74](https://github.com/ly2xxx/yang_film_studio/pull/74) | merged |
| 2: Norbert's sets | `007-safe-mode-piece-2-norbert-s` | [79](https://github.com/ly2xxx/yang_film_studio/issues/79) | [87](https://github.com/ly2xxx/yang_film_studio/pull/87) | merged |
| 3: The stage and the script book | `008-safe-mode-piece-3-the-stage` | [91](https://github.com/ly2xxx/yang_film_studio/issues/91) | [96](https://github.com/ly2xxx/yang_film_studio/pull/96) | merged |
| 4: Voice and video | `009-safe-mode-piece-4-voice-and` | [98](https://github.com/ly2xxx/yang_film_studio/issues/98) | [103](https://github.com/ly2xxx/yang_film_studio/pull/103) | merged |
| 5: The daily run | `010-safe-mode-piece-5-the-daily` | [106](https://github.com/ly2xxx/yang_film_studio/issues/106) | [111](https://github.com/ly2xxx/yang_film_studio/pull/111) | merged |

Status is one of: `planned`, `building` (the run has started), `in review` (the
pipeline's pull request is open), `merged`.

## Next

All five pieces are merged. What only a person or a real run can check: the first evening run on GitHub, how funny the model's own sets are, how the voice sounds, and whether each feed's terms allow earning money with the show.

## Deviations and follow-ups

- **Piece 1:** `UNSAFE` is not the plan's word list: company lawsuits, free trials and minor updates stay, and more words about crime and politics go. The model's own choice of stories is untested until a run has the key. Follow-ups from the review, for piece 5: "kills" also drops harmless headlines ("Update kills battery life"); one odd Ars Technica or TechCrunch item can lose its whole feed; `pick` shows a traceback when its file or folder is missing; the issue does not say when the list was made without the model.
- **Piece 2:** Planned twice: [81](https://github.com/ly2xxx/yang_film_studio/issues/81) is the revision that was built. `timeline` gives the line itself, as the design asks, where the plan gave positions; `end_card` must be a list; the producer's note reaches the model; invented decimals under 3 are refused. The model's own writing is untested until a run has the key. Follow-up from the review, for piece 5: a mistake in building the prompt would be reported as "the model did not answer".
- **Piece 3:** The PDF is made with reportlab, so its words can be searched and copied, where the plan drew whole pages as pictures. Norbert sways up to 6 pixels round his spot and moves from mood to mood, as the design asks; the generated spec wanted him still. On a laugh the rack lights blink twice a second and no faster, because faster flashing can harm some viewers. Emoji are left out of every picture. The sample book is not committed.
- **Piece 4:** The marker has the episode's day and `ai` or `other`, as `topics.DONE` reads it; the plan's own form would not have been recognised, and stories would have repeated. `write.run` writes `made.json` itself, because the plan's way would have named a folder that is not there. Names to read are those the facts do not have. The mouth follows the recorded voice's loudness, and the sound is raised to about -16 LUFS. The pilot was filmed with the real voice: 3:02, picture and levels checked, not listened to. Follow-up from the review, for piece 5: a story whose item keys are all unusable gets an empty marker without a warning, so it could be suggested again.
- **Piece 5:** The workflow's scripts use `gh`, not `actions/github-script`. The mail settings keep the names of the repository's secrets. A file to attach that isn't there is left out, because an episode without a video still gets its email. The scripts were rehearsed outside GitHub, with the live feeds, the real voice and video, and stand-ins for GitHub and the model. The first run on GitHub, and the model's own choice of stories and writing, are still to be seen.

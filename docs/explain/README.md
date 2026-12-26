# How yang\_film\_studio works

**Makes picture books and cartoons from film folders, and runs two daily comedy shows about sport and technology.** (?) It is for Yang and collaborators making films and daily shows.

## The way through

Film folder goes in: Film folder → Book workflow → Cartoon workflow.

```mermaid
flowchart LR
  in(["Film folder"]) --> p1
  p1["Film folder"]
  p2["Shared cards"]
  p3["Book workflow"]
  p4["Cartoon workflow"]
  p5[/"Film engine"/]
  p6[/"Shows engine"/]
  p7["Bounce Back"]
  p8["Safe Mode"]
  d1{"Approve the book stage's files?"}
  p3 -.- d1
  d2{"Record and film the cartoon now?"}
  p4 -.- d2
  p1 ==>|"film folder name"| p3
  p3 ==>|"finished book#47; folder"| p4
  p3 -->|"book run request"| p5
  p4 -->|"cartoon run request"| p5
  p2 -->|"characters, props and style"| p5
  p7 -->|"sports show folder"| p6
  p8 -->|"technology show folder"| p6
  classDef outside stroke-dasharray: 5 4
  class p5,p6 outside
```

## The parts

| Part | What it does | For developers | Where |
| :-- | :-- | :-- | :-- |
| **Film folder** | One folder holds a film's story, scenes and pictures. | films/nnn-name/ holds story.canvas, scenes/\*.md, sketches, sources and book outputs. | [`films`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/films)<br>shown by [`README.md:19`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L19) |
| **Shared cards** | Shared pieces describe the people, things and drawing style. | cards/characters, props, styles and rules are shared by every film. | [`cards`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/cards)<br>shown by [`README.md:15`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L15) |
| **Book workflow** | A short action asks an outside helper to make a picture book. | vdlc-book.yml accepts film, start, force and image\_backend, then calls ly2xxx/.vdlc-films. | [`.github/workflows/vdlc-book.yml`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-book.yml)<br>shown by [`.github/workflows/vdlc-book.yml:42`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-book.yml#L42) |
| **Cartoon workflow** (?) | An action asks an outside helper to turn a finished book into a cartoon. | vdlc-cartoon.yml handles lines, acting and film steps, calling ly2xxx/.vdlc-films. | [`.github/workflows/vdlc-cartoon.yml`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-cartoon.yml)<br>shown by [`.github/workflows/vdlc-cartoon.yml:59`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-cartoon.yml#L59) |
| **Film engine** | Outside work makes picture books and cartoons from film files. | ly2xxx/.vdlc-films runs the book and cartoon workflows. | outside this repository<br>shown by [`README.md:6`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L6) |
| **Shows engine** (?) | Outside work records, films and posts the daily shows. | ly2xxx/.vdlc-shows runs the show, voice, video, book and YouTube workflows. | outside this repository<br>shown by [`.github/workflows/bounce-back.yml:69`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/bounce-back.yml#L69) |
| **Bounce Back** (?) | The daily sports comedy show, in English and Chinese. | shows/sports-daily holds Max's settings, ESPN sources, prompts, checks, stage and episodes. | [`shows/sports-daily`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/shows/sports-daily)<br>shown by [`shows/sports-daily/README.md:1`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/shows/sports-daily/README.md#L1) |
| **Safe Mode** (?) | The daily technology comedy show, in English. | shows/tech-daily holds Norbert's settings, tech feeds, prompts, checks, stage and episodes. | [`shows/tech-daily`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/shows/tech-daily)<br>shown by [`shows/tech-daily/README.md:1`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/shows/tech-daily/README.md#L1) |

## Who decides

- **Approve the book stage's files?** A person decides. Yes: the next stage runs No: the stage is rejected ([`README.md:98`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L98) · [`README.md:99`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L99))
- **Record and film the cartoon now?** A person decides. Yes: voices and video are made No: nothing is recorded or filmed ([`README.md:117`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L117) · [`README.md:119`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L119))

## Your first day

1. Run it: `Actions → VDLC Picture Book → Run workflow` ([`README.md:76`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L76))
2. Test it: `python -m pytest -q shows/tech-daily/tests` ([`.github/workflows/safe-mode-tests.yml:30`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/safe-mode-tests.yml#L30))
3. Read first: [`README.md`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md), [`.github/workflows/vdlc-book.yml`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-book.yml), [`.github/workflows/vdlc-cartoon.yml`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-cartoon.yml)
4. Where a change goes: Add or replace notebook photos under films/nnn-name/sources/. ([`README.md:124`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L124))
5. A rule to keep: Keep engine\_ref equal to the @​ref here so workflow and Python package match. ([`.github/workflows/vdlc-book.yml:41`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-book.yml#L41))

## Words to know

| Word | Meaning |
| :-- | :-- |
| **vdlc** | Video lifecycle: making films from story to finished video. |
| **canvas** | A storyboard file for a notebook program. |
| **caller workflow** | A short set of steps that asks another place to do the work. |
| **engine** | The outside project that does the making. |
| **sketch draft** | A free book that uses notebook sketches as pictures. |
| **episode** | One finished daily show video and its files. |

(?) marks what the quoted code only partly shows.

Made from commit [`3a0183a`](https://github.com/ly2xxx/yang_film_studio/commit/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e). Every statement has a quote from the code behind it, in `map.json`.

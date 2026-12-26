# How yang\_film\_studio works

**Stores film cards, notebook sketches, storyboards and picture books, and runs workflows that turn them into books and cartoons.** (?) It is for Yang and collaborators making vdlc films.

## The way through

Notebook photo goes in: Film folder → Book workflow → Book engine → Review gate → Book output. (?)

```mermaid
flowchart LR
  in(["notebook photo"]) --> p1
  p1["Film folder"]
  p2["Shared cards"]
  p3["Book workflow"]
  p4[/"Book engine"/]
  p5["Review gate"]
  p6["Book output"]
  d1{"Approve this stage's files?"}
  p5 -.- d1
  d2{"Record and film the cartoon now?"}
  p5 -.- d2
  p1 ==>|"film folder name"| p3
  p3 ==>|"run request"| p4
  p4 ==>|"stage output for approval"| p5
  p5 ==>|"approved book files"| p6
  p2 -->|"characters, props and style"| p4
  classDef outside stroke-dasharray: 5 4
  class p4 outside
```

## The parts

| Part | What it does | For developers | Where |
| :-- | :-- | :-- | :-- |
| **Film folder** | One folder holds a film's story, scenes and pictures. | films/nnn-name/ holds story.canvas, scenes/\*.md, sketches, sources and book outputs. | [`films`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/films)<br>shown by [`README.md:19`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L19) |
| **Shared cards** | Shared pieces describe the people, things and drawing style. | cards/characters, props, styles and rules are shared by every film. | [`cards`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/cards)<br>shown by [`README.md:15`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L15) |
| **Book workflow** | A short action asks an outside helper to make a picture book. | vdlc-book.yml accepts film, start, force, image\_backend and calls the vdlc-films reusable workflow. | [`.github/workflows/vdlc-book.yml`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-book.yml)<br>shown by [`.github/workflows/vdlc-book.yml:42`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-book.yml#L42) |
| **Book engine** (?) | Outside work turns a storyboard into a picture book. | ly2xxx/.vdlc-films does canvas, script, reference sheets, pictures and PDF. | outside this repository<br>shown by [`README.md:6`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L6) |
| **Review gate** | A person checks each step and lets it continue or stops it. | The vdlc-review environment's required reviewers gate each ✋ step. | [`README.md`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md)<br>shown by [`README.md:48`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L48) |
| **Book output** | Finished words, pictures and a printable file sit in the film's folder. | book/ gets script, pictures, book.pdf and book.json after a run. | [`films/001-walter-dad/book`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/films/001-walter-dad/book)<br>shown by [`README.md:24`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L24) |

## Who decides

- **Approve this stage's files?** (?) A person decides. Yes: the next stage runs No: the stage is rejected ([`README.md:98`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L98) · [`README.md:99`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L99))
- **Record and film the cartoon now?** (?) A person decides. Yes: voices and video are made No: nothing is recorded or filmed ([`README.md:117`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L117) · [`README.md:119`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L119))

## Your first day

1. Run it: `Actions → VDLC Picture Book → Run workflow` ([`README.md:76`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L76))
2. Test it: `python -m pytest -q shows/tech-daily/tests` ([`.github/workflows/safe-mode-tests.yml:30`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/safe-mode-tests.yml#L30))
3. Read first: [`README.md`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md), [`.github/workflows/vdlc-book.yml`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-book.yml), [`shows/tech-daily/README.md`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/shows/tech-daily/README.md)
4. Where a change goes: Add notebook photos under films/nnn-name/sources/ before the book run. ([`README.md:124`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L124))
5. A rule to keep: Keep engine\_ref equal to the @​ref here so workflow and Python package match. ([`.github/workflows/vdlc-book.yml:41`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-book.yml#L41))

## Words to know

| Word | Meaning |
| :-- | :-- |
| **vdlc** | Video lifecycle: making films from story to finished video. |
| **vault** | A folder opened as a notebook. |
| **canvas** | A storyboard file for a notebook program. |
| **caller workflow** | A short set of steps that asks another place to do the work. |
| **engine** | The outside project that does the making. |
| **pull request** | Proposed changes to check before keeping them. |
| **sketch draft** | A free book that uses notebook sketches as pictures. |
| **artifact** | A file left with a run to download. |

(?) marks what the quoted code only partly shows.

Made from commit [`3a0183a`](https://github.com/ly2xxx/yang_film_studio/commit/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e). Every statement has a quote from the code behind it, in `map.json`.

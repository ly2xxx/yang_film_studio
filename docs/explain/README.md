# How yang\_film\_studio works

**It turns notebook sketches into picture books and cartoons, and makes two daily comedy shows.** It is for Yang and anybody who draws a story.

## The way through

A notebook sketch goes in: Film folders → Book maker → Cartoon maker.

```mermaid
flowchart LR
  in(["a notebook sketch"]) --> p1
  p1["Film folders"]
  p2["Book maker"]
  p3["Cartoon maker"]
  p4["Bounce Back"]
  p5["Safe Mode"]
  p6["Shared cards"]
  p7[/"Film engine"/]
  p8[/"Show engine"/]
  d1{"Is this step of the book good enough?"}
  p2 -.- d1
  d2{"Are the spoken lines right?"}
  p3 -.- d2
  p1 ==>|"the film's sketches and scene cards"| p2
  p2 ==>|"the finished picture book"| p3
  p6 -->|"who appears and the look"| p2
  p3 -->|"the film's name and the next step"| p7
  p4 -->|"the show's folder"| p8
  p5 -->|"the show's folder"| p8
  classDef outside stroke-dasharray: 5 4
  class p7,p8 outside
```

## The parts

| Part | What it does | For developers | Where |
| :-- | :-- | :-- | :-- |
| **Film folders** | Every film has a folder for its sketches, scenes and finished book. | films/nnn-name/ holds sources, story.canvas, scene cards, then book/ and cartoon/. | [`films`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/films)<br>shown by [`README.md:19`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L19) |
| **Book maker** | It writes the script, makes the pictures and binds the book. | vdlc-book.yml calls the engine's workflow: canvas, script, sheets, pictures, PDF, pull request. | [`.github/workflows/vdlc-book.yml`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-book.yml)<br>shown by [`.github/workflows/vdlc-book.yml:42`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-book.yml#L42) |
| **Cartoon maker** | It gives a finished book voices and makes its pictures move. | vdlc-cartoon.yml starts from an issue labelled vdlc-cartoon and answers replies on its pull request. | [`.github/workflows/vdlc-cartoon.yml`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-cartoon.yml)<br>shown by [`.github/workflows/vdlc-cartoon.yml:4`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/vdlc-cartoon.yml#L4) |
| **Bounce Back** | A daily comedy show about one sports story, told by Max. | show.toml, sources, prompts and stage; bounce-back.yml runs it on the shows' engine. | [`shows/sports-daily`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/shows/sports-daily)<br>shown by [`.github/workflows/bounce-back.yml:1`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/bounce-back.yml#L1) |
| **Safe Mode** | A daily comedy show about one technology story, told by Norbert. | show.toml, sources, prompts and stage; safe-mode.yml runs it on the shows' engine. | [`shows/tech-daily`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/shows/tech-daily)<br>shown by [`.github/workflows/safe-mode.yml:1`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/safe-mode.yml#L1) |
| **Shared cards** | They say who and what appears, and how it should look. | Characters, props, styles and the IP blocklist, shared by every film. | [`cards`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/cards)<br>shown by [`README.md:15`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L15) |
| **Film engine** | Another repository that does the work for books and cartoons. | ly2xxx/.vdlc-films, called at main by both film workflows. | outside this repository<br>shown by [`README.md:6`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L6) |
| **Show engine** | Another repository that records and films both shows. | ly2xxx/.vdlc-shows, pinned to one commit in each show's workflow. | outside this repository<br>shown by [`.github/workflows/safe-mode.yml:3`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/safe-mode.yml#L3) |

## Who decides

- **Is this step of the book good enough?** A person decides. Yes: The next step starts. No: It is made again or stopped. ([`README.md:98`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L98))
- **Are the spoken lines right?** A person decides. Yes: Voices are recorded and the film is made. No: A person changes the lines first. ([`README.md:119`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L119))

## Your first day

1. Run it: `Actions → VDLC Picture Book → Run workflow` ([`README.md:76`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L76))
2. Test it: `python -m pytest -q shows/tech-daily/tests` ([`shows/tech-daily/README.md:118`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/shows/tech-daily/README.md#L118))
3. Read first: [`README.md`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md), [`shows/tech-daily/README.md`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/shows/tech-daily/README.md), [`.github/workflows/safe-mode.yml`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/.github/workflows/safe-mode.yml)
4. Where a change goes: A new film starts as photos in films/nnn-name/sources/. ([`README.md:124`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L124))
5. A rule to keep: Video and audio never go into this repository. ([`README.md:133`](https://github.com/ly2xxx/yang_film_studio/blob/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e/README.md#L133))

## Words to know

| Word | Meaning |
| :-- | :-- |
| **canvas** | the story board, with one card for each scene |
| **engine** | the repository whose code does the work for this one |
| **pull request** | a page where a person looks at new work before it is kept |
| **episode** | one finished set of a daily show |

Made from commit [`3a0183a`](https://github.com/ly2xxx/yang_film_studio/commit/3a0183aa8fc33c8e70616a0207f9dc4bbd3be86e). Every statement has a quote from the code behind it, in `map.json`.

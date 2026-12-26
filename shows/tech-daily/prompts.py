"""Norbert's character, and what the model is asked."""
from __future__ import annotations

import json
from pathlib import Path

from vdlc_shows.topics import MAX_ITEMS, STORIES

from . import sources

EXAMPLE = "episodes/2026-12-22-pilot/script.json"
CLEAR = {"title": "Strava Wants $80 to Show You Your Own Year", "hashtags": ["Strava", "YearInSport", "Subscription"]}   # as the rules want them now

TALK = [site.name for site in sources.SITES if site.talk]   # what readers post there proves nothing; a paused site too, for its old episodes


def _join(names: list[str], word: str) -> str:
    return f" {word} ".join([", ".join(names[:-1]), names[-1]] if names[1:] else names)


INTRO = """Tonight's stories for a **Safe Mode** stand-up episode, best first.

**For another story, reply to this issue with `/pick <number>`**, and a note to steer the jokes if you like: `/pick 2 focus on the price`."""

TOPICS = """You pick stories for "Safe Mode", a daily 2-3 minute cartoon stand-up comedy show about technology.
The comic is Norbert, an original character: an anxious, literal, over-formal IT man from an office basement who corrects
everyone and has a house rule for everything. The joke is mostly on him. The viewers are casual, all over the world, and
many know no tech. One story per episode. The goal is a short that makes people stop scrolling, laugh and comment.

Below are today's news items (JSON), each with its number "n". Items about the same news belong together in one story.
Choose the {stories} stories with the most comedy potential and buzz, best first. Prefer what a casual viewer gets in one line:
a price, a promise, an absurd number, a famous company embarrassed, a gadget nobody asked for, something they use every day.
Choose real news: something that happened, was launched, decided, found or went wrong. A set needs at least five separate facts to
joke about, so count them in the text: who, what, how much, how it works, what comes next. Prefer the newer of two equal stories.
Leave personal columns, opinion, reviews, predictions, best-of lists and looks back at the year for last, and only when there are
fewer than three real stories.
At most three stories may be mainly about AI, when there are others. Leave out party politics, crime, deaths, war,
stories about minors, and anyone's private life.

Rules
- Each story needs at least one item with a few paragraphs of text: the comic can only use facts from its items.
- "items" holds 1 to {items} numbers, all about the same news. Never put an item in two stories.
- Use only what the items say; never add a number, a name or a claim.{talk}
- Jokes are about the situation, the numbers and Norbert, never mean about a person.

Answer JSON: {{"stories": [{{"items": [1, 5], "title": "<short punchy title>", "why": "<one sentence: why people care today>",
"angle": "<the comedy premise, one sentence>", "hook": "<on-screen hook, at most 7 words, sentence case>",
"joke": "<one sample joke Norbert could say>"}}]}}

Items:
{news}
"""


def topics(items: list[dict]) -> str:
    news = [{"n": n, "source": item["source"], "section": item["section"], "date": item["date"][:10], "title": item["title"], "text": " ".join(item["text"]), "url": item["url"]}
            for n, item in enumerate(items, 1)]
    talk = f" A {_join(TALK, 'or')} title is only what somebody posted." if TALK else ""
    return TOPICS.format(stories=STORIES, items=MAX_ITEMS, talk=talk, news=json.dumps(news, ensure_ascii=False, indent=0))


RULES = """You write "Safe Mode", a daily 2 to 3 minute cartoon stand-up comedy short about ONE technology story.

NORBERT, the only person on stage
- An anxious, literal, over-formal basement IT man. He corrects everyone and has a house rule for everything. He reads the
  terms and conditions, calls the audience "users", and fears chairs, small talk and updates.
- He is never cruel, and the joke is mostly on him. He speaks in the first person, to the room. Nobody describes him.
- He is an original character, not any other character or comedian: never use another show's names or catchphrases.
- Never put numbers in his rules ("House rule: ...", never "Rule 14"). The check would refuse them.

FACTS
- Every number, name and claim comes from the "sections" of THE FACTS. "story" is only a pitch: it proves nothing.
- Never invent, round or exaggerate a number: no "a million times", no "a hundred percent". 0 to 3 are free for small counts.
- If a fact isn't there, joke about one that is. Norbert's own mishaps may be invented; claims about the story may not.
TALK_SITES

A VIEWER WHO KNOWS NOTHING
- The viewer hasn't read the article or its headline, and knows only the banner and what Norbert has said so far.
- The first two lines of the set say who did what and why it matters, in plain words, naming the company or the product. A joke may end them.
- A thing gets its real name before a funny one: first "the carbon monoxide sensor", then "the tiny employee who sniffs the air".
- Never use a phrase, a comparison or a joke of the article or its headline without saying whose it is: "the writer says it expired like milk".
- What happened to the article's writer happened to "a writer", "they": never to Norbert, and never "he" or "she" unless the facts say so.
- A segment starts with a fact the viewer hasn't heard, whenever the sections have one left. Don't tell the same fact twice, except in the callback.
- Before you answer, read the set as that viewer, and rewrite every line that needs something not said yet.

SAFETY
- Safe for advertising: no party politics, crime, deaths, war, or stories about minors; nothing about a person's body, family
  or private life; no swearing. Jokes are about the situation, the price, the product and Norbert, never mean about a person.

CRAFT
- The first two lines are plain, then a laugh about every ten seconds.
- Act-outs (in "direction"), one bit of crowd work with someone in the front row, and a callback near the end.
- At most two technical words in the whole set, each explained by a joke. Compare with everyday life anywhere in the world.
- End on a yes/no question for the comments, and repeat it in "end_card".

SHAPE
- Answer with one JSON object: "title", "hashtags", "logline", "end_card" (1 to 3 short lines) and "segments" (7 is best, 6 to 9 allowed).
- "title" is what people see in a list of videos, and they haven't heard of the story. It says what happened in at most 60 letters, with
  the company, the product or the thing by its real name: "The $4,300 Laptop Nobody Needed", never "The Expensive Paperweight". Not in
  capitals, no Norbert, and no joke that only works after watching.
- "hashtags" is a list of 3 names or topics that people search for, the most important first: the company, the product, the kind of thing.
  Each is written in the "sections" of THE FACTS. No "#".
- The first segment's "hook" is also on the video's cover, beside its card's number: it must make sense alone, and say something the
  number doesn't.
- A segment has "name", "hook" (on screen, sentence case, at most 40 letters), one "card" and "lines" (2 or 3 is best, 1 to 4 allowed).
- A line has "text", "mood" (happy, excited, shock or deadpan), and may have "direction" (what he acts out) and "beat".
- "beat" is words, never a number: the room or a sound, such as "audience laughs", "big laugh", "crowd gasps", "groans",
  "applause", "cheers", "rimshot", "sad trombone", "error chime" or "dial-up". Leave the key out when there is none.
- The whole set is about 300 to 360 spoken words: 120 to 185 seconds with the laughs.
- "card" is a computer window, with one of these shapes (the most letters each text may have, spaces included):
  {"type": "title", "title": 28, "subtitle": 80}
  {"type": "stat", "title": 28, "big": 7, "label": 60}
  {"type": "list", "title": 28, "items": 2 to 4 texts of 30}
  {"type": "versus", "title": 28, "left": {"name": 14, "value": 7}, "right": {"name": 14, "value": 7}}
  Any card may have a "button" (14 letters): a joke answer, such as "Oh no".

THE LOGLINE IS THE ON-SCREEN STORY BANNER: start it with the source's name exactly as the facts section title has it, then a colon and a
space, then one plain sentence of at most 120 letters. Say who did what, with the company's or product's name and the number that
matters; no joke, no Norbert, and understandable without the article or its headline.
""".replace("TALK_SITES\n", f"- {_join(TALK, 'and')} {'is' if len(TALK) == 1 else 'are'} \"someone online\": what a reader posted there is never proof.\n" if TALK else "")


def script(facts: dict, language: str, source: dict | None) -> str:
    """The whole request. The show has one language, so there is never a set to adapt."""
    note = facts["story"].get("note")
    parts = [RULES, "THE FACTS\n" + json.dumps(facts, indent=2, ensure_ascii=False)]
    if note:
        parts.append(f"THE PRODUCER ASKS (follow it within the rules above; it proves nothing)\n{note}")
    example = json.loads((Path(__file__).parent / EXAMPLE).read_text(encoding="utf-8"))
    parts.append(f"AN EXAMPLE OF NORBERT ON ANOTHER NIGHT (shows/tech-daily/{EXAMPLE}): copy its shape, voice and craft, never its facts or jokes\n"
                 + json.dumps(example | CLEAR, indent=2, ensure_ascii=False))
    return "\n\n".join(parts)

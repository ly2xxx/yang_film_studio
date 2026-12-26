"""Max's character, and what the model is asked, in English and in Chinese."""
from __future__ import annotations

import json
import re
from pathlib import Path

from vdlc_shows.topics import STORIES

from . import sources

EPISODES = Path(__file__).resolve().parent / "episodes"
TOLD = 2   # how many earlier sets about a club the writer reads
CLEAR = {"en": {"title": "Manchester United Are Bottom at Christmas", "hashtags": ["ManchesterUnited", "PremierLeague", "Arsenal"]},   # as the rules want them now
         "zh": {"title": "曼联圣诞节排名倒数第一"}}
EXAMPLES = {"en": "2026-12-22-man-united", "zh": "2026-12-22-man-united-zh"}   # the finished sets the model is shown

INTRO = """Today's stories for a **Bounce Back** stand-up episode, best first.

**Story 1 is being made now** (or the next one, if its script does not pass the checks), language: **{language}**. The pull request will be linked in a comment here for you to review.

**For another story, reply to this issue with `/pick <number>`**, for example `/pick 2`. Add a language to change it (`/pick 2 chinese`, `english` or `all`), and a note to steer the jokes: `/pick 2 chinese focus on the manager`."""

TOPICS = """You pick stories for "Bounce Back", a daily 2-3 minute cartoon stand-up comedy show about sport.
The host, Max, is an armchair fan. The audience is the whole world, above all China, Britain and the
rest of Europe and Asia: mostly casual viewers, not Americans. One story per episode. The goal is
a short that makes people stop scrolling, laugh, and comment, so it earns views.

From the candidate stories below (JSON), choose the {n} with the most comedy potential and buzz
today. Prefer stories a casual fan gets in one line: a giant brought low, an absurd number, an
upset, a streak, a record, a drama, a famous name. Avoid stories that are only about an injury,
a death, a crime, or someone's private life.

Balance matters. Choose stories people know in Beijing, London and Lagos: big football clubs, Messi,
Neymar, Formula 1, tennis stars, a cricket shock. Cover at least three different sports when the
candidates allow, and at most three stories from one league. At most two may come from American
leagues (NBA, NFL, NHL, college sport, MLS), only when someone outside America would care, and never first.
The first story becomes today's episode in English and Chinese: make it one that casual fans in both China
and Britain already care about (a big football club or star, Formula 1, tennis), not cricket.

A candidate with "made_before" is a club that had an episode about that match that day. Choose it only when its news
is a new event (a manager sacked, a star sold), never for more talk about the same match.

Use ONLY the facts in the candidates; never add a number, name or claim that is not there.
Jokes may be about the situation, the numbers and the host himself, never mean about a player.
Give each story its own kind of joke, about that story: compare it with everyday life anywhere
(work, trains, takeaway, families, phones), never with jogging or running. The sample joke never has the
shape "That's not X, that's Y".

Answer JSON: {{"stories": [{{"items": [<the candidate's "n", only one>], "title": "<short punchy topic title>",
"why": "<one sentence: why people care today>", "angle": "<the comedy premise, one sentence>",
"hook": "<on-screen hook, at most 7 words, capitals>", "joke": "<one sample joke Max could say>"}}]}}
Best first.

Candidates:
{candidates}
"""


def topics(items: list[dict]) -> str:
    candidates = [{"n": n} | {key: item[key] for key in ("league", "teams", "score", "title", "summary")}
                  | {"news": [f"{one['headline']}: {one['description']}" for one in item["news"][:6]]}
                  | ({"made_before": item["made_before"]} if item.get("made_before") else {}) for n, item in enumerate(items, 1)]
    return TOPICS.format(n=STORIES, candidates=json.dumps(candidates, ensure_ascii=False, indent=1))


ENGLISH = """You write "Bounce Back", a daily 2-3 minute cartoon stand-up comedy short about ONE sports story.
The comic is Max, an original character: an armchair fan who has never finished a jog, warm, quick,
a little self-deprecating. He is not any real comedian; never copy a real comic's catchphrases or bits.

THE STORY
{story}

THE FACTS (the only source of truth)
{facts}
{told}
RULES
- Every number, name, date, score, quote and claim comes from THE FACTS. Never invent or round a
  number, never add a player, a record or a history the facts do not state. If a fact is not there,
  joke about something that is. Numbers may be digits or words, but they must match the facts.
  Never exaggerate with numbers: no "a million times", no "a hundred percent".
- Jokes target the situation, the numbers, the fans' pain and Max himself; never mean about a
  player's body, family, private life, race, religion or nationality; nothing about injuries, deaths
  or crimes as punchlines; no swearing. Family friendly, but with bite.
- Stand-up craft: the first line states the hook. A laugh about every ten seconds. Use act-outs
  (a "direction" telling Max what to mime), one bit of crowd work (talking to someone in the front
  row), the rule of three, a deadpan tag after a big laugh, and a callback in the closer.
- Max's own life is where the big laughs are. In at least four segments the punchline is something that
  happened to him (at work, in his kitchen, with his family, on his phone, on the bus): a tiny story with one
  odd detail, set against the fact. "I've had more wins against the vending machine at work" beats any clever
  name for the club. Invent new ones for this story.
- Change the kind of joke from line to line: a tiny story, an act-out, a confession, a wrong conclusion, a bad
  plan, a question he answers himself. The shape "That's not X, that's Y" (or "X is not X; it's Y") may be used
  at most 2 times in the whole set, better once; code counts it.
- The viewer may live anywhere and may never have watched this sport. Open with one plain sentence that
  says who, what and why it is surprising; never just read out the hook. No play-by-play: tell only the
  two or three moments that matter. Never cite a source on stage ("the report says", "according to"). At most two technical terms in the whole set, each explained by a joke.
- Compare with everyday life anywhere in the world, a different comparison each time. Max's own gag
  (he has never finished a jog) may appear once at most, better not at all.
- Shape: 7 to 9 segments, 2 or 3 lines each, about 330 to 420 spoken words in all (2-3 minutes).
  Segment 1 sets up the story; the last segment is the closer, ending on a yes/no question for the
  comments (repeat it in end_card).
- "title" is what people see in a list of videos, and they haven't heard of the story. It says who and what, in at
  most 60 letters: the club, the star or the event by name, then what happened. "Arsenal Want to Borrow Vinícius",
  never "Borrowing Vinícius"; "Ten-Man Villa Beat Chelsea", never "Ten Men, Three Points". Not in capitals, and no joke
  that only works after watching.
- "hashtags" is a list of 3 names that people search for, the most important first: the club, the star, the
  competition. Each is written in THE FACTS. No "#".
- Each segment has a hook: an on-screen line, CAPITALS, at most 34 characters, with the shocking fact. The first one is
  also on the video's cover, beside its card's number: it must make sense alone, and say something the number doesn't.
- Each segment has one "card", one of:
  {{"type": "title", "title": "...", "subtitle": "..."}}   (subtitle: at most 60 characters)
  {{"type": "score", "away": {{"name": "...", "score": 2}}, "home": {{"name": "...", "score": 3}}, "note": "..."}}
  {{"type": "stat", "big": "20th", "label": "..."}}   (big: at most 8 characters, label: at most 75)
  {{"type": "list", "title": "...", "items": ["...", "..."]}}   (title: at most 30 characters; at most 5 items of at most 46 characters each)
- Each line: "text" (what Max says), "mood" (one of happy, excited, shock, deadpan), optional
  "direction" (an act-out) and optional "beat" (the audience: "audience laughs", "big laugh",
  "groans", "applause", "cheers", or a sound: "rimshot", "sad trombone", "air horn").
{note}
Answer with JSON only, in exactly this shape (this example is another episode: copy its shape and
its craft, never its facts or jokes):
{example}
"""

CHINESE = """你是中文脱口秀节目《触底反弹》（Bounce Back）的编剧。节目每天一期，卡通单口喜剧，2 到 3 分钟，只讲一个体育故事。
演员叫麦克斯，原创角色：资深沙发球迷，一次步都没跑完过，热情、反应快、爱自嘲。他不是任何真实的喜剧演员，不要模仿真人的口头禅或段子。
观众是中国大陆的普通年轻人，不一定懂这项运动。用简体中文、地道的口语写，要像在台上说话，不要翻译腔。

【故事】
{story}

【事实】（唯一的依据，{sites} 英文原文）
{facts}
{told}{source}
【规则】
- 每一个数字、名字、日期、比分、引语、说法都必须来自【事实】。不许编造或四舍五入，不许加事实里没有的球员、纪录、历史。没有的事实就别用，换一个笑点。
  数字用阿拉伯数字或中文数字都行，但必须和事实一致；不要用“十分精彩”“一百个不愿意”这类带数字的夸张说法。
  不要用数字夸张，例如 "a million times"、"a hundred percent"。讲进球顺序、比赛过程时，先核对时间。
- 笑点对准处境、数字、球迷的痛苦和麦克斯自己；不拿球员的身材、家庭、私生活、种族、宗教、国籍开玩笑；不拿伤病、死亡、犯罪当笑点；不涉及政治；不说脏话。
- 笑点要长在中国观众的生活里：熬夜看球、外卖、挤地铁、加班、年终奖、过年催婚、办了卡不去的健身房、抢红包、相亲、谐音梗、网络用语。
  每个比喻一听就懂，一场里不要重复同一个梗，不要照抄下面例子里的梗。谐音梗最多两个，必须真的谐音。
- 观众很可能从没看过这项运动。第一段用一句大白话说清楚：谁、发生了什么、为什么让人吃惊。不要复述比赛流水账，只讲最关键的两三个瞬间。台上不要说“报告说”“据报道”。
  整场最多两个专业术语（比如“第四档”“首攻线”这种），每个都要用一个笑话顺便解释清楚。少见的译名第一次出现时说明他是谁。
- 麦克斯“从没跑完步”这个梗全场最多用一次，最好不用。
- 脱口秀的手艺：第一句就把钩子抛出来；先铺垫、再抖包袱，包袱放在句子最后；大约每十秒一个笑点；有现场表演（"direction" 写麦克斯演什么）；
  有一次和前排观众互动；用三段式；大笑之后冷面补一刀；结尾呼应前面的梗。
- 最大的笑点来自麦克斯自己的生活：至少四段的包袱是他自己身上发生的事（上班、厨房、家人、手机、挤地铁），一个很短的小故事，带一个奇怪的细节，和事实对着来。
  不要只给球队起外号。每一期都要写新的，不要重复。
- 每句换一种笑法：小故事、现场表演、自我坦白、错误的结论、馊主意、自问自答。“这不是X，这是Y”这种句式全场最多 2 次，最好一次，程序会数。
- 结构：7 到 9 段，每段 2 到 3 句，台词总共 400 到 600 个汉字（2 到 3 分钟）。
  第一段交代故事，让外行也听懂；最后一段收尾，用一个“会还是不会”这样的二选一问题引导评论（end_card 里再写一遍）。
- "title" 是观众在视频列表里看到的标题，他们还没听说过这件事：写清楚是谁、发生了什么，点出球队、球星或赛事的名字，最多 20 个汉字。
  写“阿森纳想租维尼修斯”，不要写“借来的旗舰机”这种看完才懂的梗。
- 每段有一个钩子 "hook"：屏幕上的一行字，最多 17 个汉字，写最惊人的事实。第一段的钩子也印在视频封面上，就在卡片数字旁边：单独看也要看得懂，不要重复那个数字。
- 每段有一张卡片 "card"，四选一：
  {{"type": "title", "title": "……", "subtitle": "……"}}   （subtitle 最多 30 个汉字）
  {{"type": "score", "away": {{"name": "……", "score": 2}}, "home": {{"name": "……", "score": 3}}, "note": "……"}}
  {{"type": "stat", "big": "倒数第一", "label": "……"}}   （big 最多 5 个汉字或 8 个字符；label 最多 75 个字母的宽度，即 37 个汉字）
  {{"type": "list", "title": "……", "items": ["……", "……"]}}   （title 最多 30 个字母的宽度，即 15 个汉字；最多 5 条，每条最多 46 个字母的宽度，即 23 个汉字）
- 每句台词："text"（麦克斯说的话，中文），"mood"（只能是英文 happy、excited、shock、deadpan 之一），可选 "direction"（中文，表演说明），
  可选 "beat"（只能用英文："audience laughs"、"big laugh"、"crowd gasps"、"groans"、"applause"、"cheers"、"rimshot"、"sad trombone"、"air horn"）。
- "names"：台词和卡片里用到的每一个人名、队名，写成 {{"en": "事实里的英文原名", "zh": "你用的中文名"}}。用中国球迷通行的译名；拿不准译名的人就不要提。
{note}{adaptation}
只输出 JSON，结构和下面的例子完全一样（例子是另一期节目：学它的结构和手艺，不要用它的事实和笑点）：
{example}
"""

ADAPT = """
【英文版】（这一期已经写好的英文脱口秀）
{english}

这不是翻译，是改编：段落和事实可以跟着英文版走，但每个笑点都要重新找落点。英文梗在中文里不好笑，就换成中国观众生活里的梗；
英文版里如果有和【事实】对不上的地方，以【事实】为准。中文版必须和英文版一样好笑，甚至更好笑。
"""

ADAPT_NOTES = """- "adaptation"：8 到 14 条改编说明，每条 {"en": "英文版原句", "zh": "对应的中文台词", "why": "为什么这么改，一句话"}。中文版新加的笑点，en 写 "(new in Chinese)"。
"""


RESULTS = re.compile(r": (?:league )?results")
ALREADY = {"en": """
ALREADY TOLD (what Max said in his last sets about this club; the viewers have heard it)
Lead with what is new. Use at most two facts from here, only where the story needs them, and none of these jokes or comparisons.
""", "zh": """
【已经讲过】（麦克斯前几期讲这支球队时说过的话，观众都听过了）
先讲新的事。这里的事实最多再用两个，而且只在故事需要时才用；这里的笑点和比喻一个都不要再用。
"""}


def _facts(facts: dict) -> str:
    return "\n\n".join(section["title"].upper() + "\n" + "\n".join(f"- {line}" for line in section["lines"]) for section in facts["sections"])


def _clubs(facts: dict) -> set[str]:
    """The clubs a fact sheet is about: the two sides of its match, and the club whose results it lists."""
    games = facts.get("games") or []
    sides = {side.get("name") for side in (games[0].get("home"), games[0].get("away")) if isinstance(side, dict)} if len(games) == 1 else set()   # more is a round-up
    return {name for name in sides if name} | {section["title"].split(":")[0] for section in facts.get("sections") or [] if RESULTS.search(section["title"])}


def _told(facts: dict, language: str) -> str:
    """What Max said in the last sets about the same club, so that he doesn't say it again."""
    clubs, said = _clubs(facts), []
    for path in sorted(EPISODES.glob("*/facts.json"), reverse=True):
        file = path.with_name("script.json")
        if len(said) == TOLD or not file.is_file() or path.parent.name.endswith("-zh") != (language == "zh"):
            continue
        if clubs & _clubs(json.loads(path.read_text(encoding="utf-8"))):
            script = json.loads(file.read_text(encoding="utf-8"))
            said.append("\n".join(f"- {line['text']}" for segment in script["segments"] for line in segment["lines"]))
    return ALREADY[language] + "\n\n".join(said) + "\n" if said else ""


def _set(script: dict, *more: str, **now: object) -> str:
    """A finished set for the model to read, without "say", which only a person writes. `now` is what a set has today that this one lacks."""
    segments = [segment | {"lines": [{key: value for key, value in line.items() if key != "say"} for line in segment["lines"]]} for segment in script["segments"]]
    return json.dumps({key: script.get(key) for key in ("title", "logline", "end_card")} | now | {"segments": segments} | {key: script.get(key) for key in more},
                      ensure_ascii=False, indent=1)


def script(facts: dict, language: str, source: dict | None) -> str:
    """The whole request. A Chinese set adapts the English one in `source`, if there is one."""
    story, chinese = facts["story"], language == "zh"
    note = story.get("note")
    example = json.loads((EPISODES / EXAMPLES[language] / "script.json").read_text(encoding="utf-8"))
    fields = {"story": "\n".join(f"{key}: {value}" for key, value in story.items() if value and key != "note"), "facts": _facts(facts),
              "told": _told(facts, language)}
    if not chinese:
        return ENGLISH.format(**fields, note=f"- The producer asks: {note}\n" if note else "", example=_set(example, **CLEAR["en"]))
    return CHINESE.format(
        **fields, sites=sources.named("zh", sources.sites_of(facts)), note=f"- 制片人的要求：{note}\n" if note else "", source=ADAPT.format(english=_set(source)) if source else "",
        adaptation=ADAPT_NOTES if source else "", example=_set(example, "names", *(["adaptation"] if source else []), **CLEAR["zh"]))

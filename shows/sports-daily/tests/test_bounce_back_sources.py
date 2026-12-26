"""Bounce Back's news: ESPN's stories, those already made, their order, the facts, the marker and the issue."""
from __future__ import annotations

import datetime as dt
import gzip
import io
import json
from pathlib import Path

import pytest

from vdlc_shows import llm, settings, topics, write

FOLDER = Path(__file__).resolve().parents[1]
SHOW = settings.load(FOLDER)
sources, prompts = SHOW.module("sources"), SHOW.module("prompts")
TODAY, GAME = dt.date(2026, 12, 22), "soccer/eng.1:401879204"
NOTHING = {"events": [], "articles": []}


def side(where, tid, name, score):
    return {"homeAway": where, "team": {"id": tid, "displayName": name}, "score": score}


def event(completed=True, headlines=(), number="401879204"):
    return {"id": number, "date": "2026-12-20T16:30Z", "competitions": [{
        "date": "2026-12-20T16:30Z", "competitors": [side("home", "359", "Arsenal", "3"), side("away", "360", "Manchester United", "2")],
        "status": {"type": {"completed": completed, "detail": "FT"}}, "headlines": list(headlines)}]}


def article(headline, published="2026-12-21T10:00Z", teams=(), match=None, number=None, players=()):
    tags = [{"type": "team", "teamId": int(tid), "team": {"id": int(tid), "description": name}} for tid, name in teams]
    tags += ([{"type": "event", "eventId": int(match)}] if match else []) + [{"type": "athlete", "athleteId": int(one)} for one in players]
    return {"headline": headline, "description": headline + ".", "published": published, "categories": tags, "links": {"web": {"href": "https://www.espn.com/x"}}} | ({"id": number} if number else {})


UNITED, ARSENAL, CHELSEA = ("360", "Manchester United"), ("359", "Arsenal"), ("363", "Chelsea")
NEWS = [article("United bottom at Christmas", teams=[UNITED]), article("Can United avoid the drop?", "2026-12-21T12:00Z", [UNITED, ARSENAL], "401879204"),
        article("Chelsea sign a striker", "2026-12-21T09:00Z", [CHELSEA]), article("Too old", "2026-12-10T09:00Z", [CHELSEA]),
        article("United player indicted by grand jury", "2026-12-21T11:00Z", [UNITED])]


@pytest.fixture
def espn(monkeypatch, tmp_path):
    """Serves these answers by a part of the address, and counts no episode as made. An error is raised."""
    monkeypatch.setattr(sources, "EPISODES", tmp_path / "episodes")

    def use(**more):
        answers = {"eng.1/scoreboard?dates=20261220": {"events": [event()]}, "eng.1/news": {"articles": NEWS}} | more
        def get(url):
            found = next((answer for part, answer in answers.items() if part in url), NOTHING)
            if isinstance(found, Exception):
                raise found
            return found
        monkeypatch.setattr(sources, "get_json", get)
        monkeypatch.setattr(sources, "get", lambda url, *_: b'<rss version="2.0"><channel/></rss>')   # the other sites say nothing
    use()
    return use


@pytest.fixture
def today(monkeypatch):
    class Clock(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 22, 6, 30, tzinfo=tz)
    monkeypatch.setattr(dt, "datetime", Clock)


def story(key, league, title="t", **more):
    """A story as items() gives it."""
    return {"key": key, "league": league, "path": key.split(":")[0], "event": None, "team": None, "teams": [], "score": "", "title": title, "summary": "s", "news": [], "text": ["s"]} | more


def headlines(one):
    return {news["headline"] for news in one["news"]}


# ---------------------------------------------------------------- the day's stories

def test_team_news_joins_the_match_and_the_team_in_the_news_is_followed(espn):
    found = {one["key"]: one for one in sources.gather(TODAY)}
    game = found[GAME]
    assert headlines(game) == {"United bottom at Christmas", "Can United avoid the drop?"} and game["team"] == "360"
    assert game["score"] == "Manchester United 2, Arsenal 3 (FT)" and game["teams"] == ["Manchester United", "Arsenal"] and game["heat"] == 4
    assert set(found) == {GAME, "soccer/eng.1:team:363"} and headlines(found["soccer/eng.1:team:363"]) == {"Chelsea sign a striker"}


def test_a_match_still_being_played_is_no_story(espn):
    espn(**{"eng.1/scoreboard?dates=20261220": {"events": [event(completed=False)]}, "eng.1/news": NOTHING})
    assert sources.gather(TODAY) == []


def test_a_match_needs_two_sides_and_an_end():
    alone = event()
    alone["competitions"][0]["competitors"].pop()
    assert sources.finals({"events": [alone, event(completed=False), event(number="7")]})[0]["id"] == "7" and len(sources.finals({"events": [alone, event(completed=False)]})) == 0


def test_the_team_most_in_the_news_is_followed(espn):
    news = [article(f"News {n}", teams=[team], match="401879204") for n, team in enumerate((UNITED, ARSENAL, ARSENAL))]
    espn(**{"eng.1/news": {"articles": news}})
    assert [one["team"] for one in sources.gather(TODAY)] == ["359"]


def test_an_article_can_be_read_later_and_a_clip_has_nothing_to_read(espn):
    clip = article("A clip", teams=[CHELSEA], number=8) | {"type": "Media"}
    espn(**{"eng.1/scoreboard?dates=20261220": NOTHING, "eng.1/news": {"articles": [article("An article", teams=[CHELSEA], number=7), clip]}})
    assert [[(news["headline"], news["id"]) for news in one["news"]] for one in sources.gather(TODAY)] == [[("An article", "7"), ("A clip", "")]]


def test_news_without_a_team_is_a_story_and_an_article_counts_once(espn):
    boss, star = article("Who will be Ferrari's next boss?", number=5), article("Messi says goodbye", players=[45843], number=6)
    espn(**{"eng.1/news": NOTHING, "eng.1/scoreboard?dates=20261220": NOTHING, "f1/news": {"articles": [boss, star]}, "soccer/all/news": {"articles": [star]}})
    assert sorted(one["key"] for one in sources.gather(TODAY)) == ["racing/f1:athlete:45843", "racing/f1:news:5"]


def test_a_feed_that_fails_is_reported_and_the_others_stay(espn, capsys):
    espn(**{"eng.1/scoreboard?dates=20261222": {"events": [event()]}, "f1/news": OSError("no answer")} | {f"{league}/scoreboard": OSError("no answer") for league in ("esp.1", "ita.1")})
    assert [one["key"] for one in sources.gather(TODAY)] == [GAME, "soccer/eng.1:team:363"]   # and no league shows another's matches
    said = capsys.readouterr()
    assert "::warning" in said.out + said.err and "Formula 1 news" in said.out + said.err and "Serie A scores" in said.out + said.err


@pytest.mark.parametrize("title, recap, expected", [
    ("Player arrested", "— Police came.", ("Manchester United at Arsenal", "")), ("At the death", "— A late goal.", ("At the death", "A late goal."))])
def test_only_a_sensitive_title_or_recap_of_a_match_is_blanked(espn, title, recap, expected):
    espn(**{"eng.1/scoreboard?dates=20261220": {"events": [event(headlines=[{"shortLinkText": title, "description": recap}])]}})
    assert (sources.gather(TODAY)[0]["title"], sources.gather(TODAY)[0]["summary"]) == expected


@pytest.mark.parametrize("text", [
    None, "", "shooting 31 percent from the field", "sudden death", "bowled the death overs", "at the death", "on the court", "off court", "down the court", "back on-court",
    "home court", "full court", "Centre Court", "court one", "court 3", "shooting guard", "shooting percentage", "shooting night", "shooting slump", "shooting streak",
    "three-point shooting", "free-throw shooting", "field-goal shooting", "poor shooting", "cold shooting", "jump shooting", "charged down", "charged forward", "charged towards"])
def test_ordinary_sports_words_are_not_sensitive(text):
    assert sources.sensitive(text) is False


@pytest.mark.parametrize("text", ["arrest at the death", "He is on trial in a London court.", "A shooting outside the stadium delayed kick-off.",
                                  "The former captain died on Sunday.", "charged with assault"])
def test_a_sensitive_word_counts_beside_a_sports_phrase(text):
    assert sources.sensitive(text) is True


def test_a_match_in_two_leagues_feeds_is_one_story(espn):
    espn(**{"uefa.champions/news": {"articles": [article("Europe watches Arsenal", "2026-12-21T13:00Z", [ARSENAL], "401879204")]}})   # without the score
    (game,) = [one for one in sources.gather(TODAY) if one["event"]]
    assert game["key"] == GAME and headlines(game) == {"United bottom at Christmas", "Can United avoid the drop?", "Europe watches Arsenal"}


def test_general_football_news_joins_the_match_in_its_own_league(espn):
    espn(**{"soccer/all/news": {"articles": [article("Everyone talks about it", match="401879204"), article("Another match", match="77")]}})
    found = {one["key"]: headlines(one) for one in sources.gather(TODAY)}
    assert "Everyone talks about it" in found[GAME] and found["soccer/all:77"] == {"Another match"}


def test_the_most_talked_about_come_first_and_no_league_fills_the_list(espn):
    recap = {"type": "Recap", "description": "A recap.", "shortLinkText": "Drama"}
    games = [event(number=str(n), headlines=[recap] if n == 3 else []) for n in range(1, 9)]
    news = [article(f"Match {n}", match=str(n)) for n in range(1, 9)] + [article("Match 8 again", match="8")]
    espn(**{"eng.1/scoreboard?dates=20261220": {"events": games}, "eng.1/news": {"articles": news}, "esp.1/news": {"articles": [article("Elsewhere", number="5")]}})
    found = [one["key"] for one in sources.gather(TODAY)]
    assert found[:2] == ["soccer/eng.1:8", "soccer/eng.1:3"] and sum("eng.1" in key for key in found) == 5 and "soccer/esp.1:news:5" in found


def test_the_story_with_a_score_is_kept_with_all_the_news():
    def feed(key, *titles, score="", **mentions):
        return {"key": key, "path": key.split(":")[0], "score": score, "news": [{"headline": one} for one in titles], "mentions": {team[1:]: n for team, n in mentions.items()}}
    one, other = sources._merge_events([feed("soccer/eng.1:77", "A", t359=2), feed("soccer/esp.1:77", "B", "A", score="1-0", t359=3, t360=1), feed("soccer/eng.1:team:360", "C")])
    assert (one["key"], one["score"], [n["headline"] for n in one["news"]], one["mentions"]) == ("soccer/esp.1:77", "1-0", ["A", "B"], {"359": 5, "360": 1})
    assert other["key"] == "soccer/eng.1:team:360" and len(sources._merge_events([feed("soccer/eng.1:77", "A"), feed("basketball/nba:77", "B")])) == 2


def test_espn_is_read_with_the_shows_name_and_compressed(monkeypatch):
    seen = []

    class Answer(io.BytesIO):
        headers = {"Content-Encoding": "gzip"}
    monkeypatch.setattr(sources.urllib.request, "urlopen", lambda request, timeout: seen.append((request, timeout)) or Answer(gzip.compress(b'{"a": 1}')))
    assert sources.get_json("https://site.api.espn.com/x") == {"a": 1}
    assert seen[0][0].get_header("User-agent").startswith("bounce-back") and seen[0][1] == 30


# ---------------------------------------------------------------- the stories already made

NEWS_KEYS = ["soccer/eng.1:team:360", "tennis/atp:athlete:42", "golf/pga:news:7"]


def test_a_match_is_made_once_whichever_feed_it_comes_from(espn):
    for marker in ("soccer/eng.1:77 2026-01-15", "soccer/eng.1:77"):   # an old pull request has no day
        done = sources.done_stories([marker], TODAY)
        assert done == {"soccer/eng.1:77", "event:77"} and sources.is_done({"key": "soccer/all:77", "score": "1-0"}, done)
        assert not sources.is_done({"key": "soccer/eng.1:78"}, done) and not sources.is_done({"key": "soccer/eng.1:team:77"}, done)
    assert sources.done_stories([], TODAY) == set()


@pytest.mark.parametrize("key", NEWS_KEYS)
def test_other_news_is_left_out_for_seven_days(espn, key):
    done = lambda *markers: key in sources.done_stories(list(markers), dt.date(2026, 1, 15))
    assert done(f"{key} 2026-01-08") and done(key) and done(f"{key} 2026-13-45") and done(f"{key} 2026-01-13", f"{key} 2026-01-01")
    assert not done(f"{key} 2026-01-07") and not done("words in no marker's shape")


def test_an_episode_before_the_match_leaves_the_result_for_later(espn):
    picked = {"sources": [story(GAME, "Premier League")]}
    before = sources.mark(picked, {"games": []}, "2026-12-22")
    assert before == f"{GAME}:before 2026-12-22"
    done = sources.done_stories([before], TODAY)
    assert sources.is_done({"key": GAME, "score": ""}, done) and not sources.is_done({"key": GAME, "score": "3-2"}, done)
    assert sources.mark(picked, {"games": [{}]}, "2026-12-22") == f"{GAME} 2026-12-22"
    assert sources.mark({"sources": [story(GAME, "x", score="3-2")]}, {"games": []}, "2026-12-22") == f"{GAME} 2026-12-22"   # it was over; only its summary could not be read
    assert sources.mark({"sources": [story("golf/pga:news:7", "Golf")]}, {"games": []}, "2026-12-22") == "golf/pga:news:7 2026-12-22"


@pytest.mark.parametrize("key", ["", "a b", "a:1-->", "<b>"])
def test_a_key_that_would_break_the_marker_marks_nothing(key):
    assert sources.mark({"sources": [story("x:1", "Golf") | {"key": key}]}, {"games": []}, "2026-12-22") == "" and sources.mark({}, {}, "2026-12-22") == ""


def test_an_episode_in_the_repository_counts_as_made(espn, tmp_path):
    for name, games in (("2026-12-20-cup", [{"id": "5"}]), ("2026-12-21", [{"id": "6"}, {"id": "7"}])):
        (tmp_path / "episodes" / name).mkdir(parents=True)
        (tmp_path / "episodes" / name / "facts.json").write_text(json.dumps({"games": games}))
    assert sources.done_stories([], TODAY) == {"event:5"}
    made = ["soccer/eng.1:77 2026-12-18", "soccer/all:77 2026-12-19", "soccer/eng.1:78:before 2026-12-17", "soccer/eng.1:team:3 2026-12-19", "soccer/eng.1:79"]
    assert sources.made_days(made) == {"77": "2026-12-19", "78": "2026-12-17", "5": "2026-12-20"}


def test_fresh_news_about_a_club_outlives_its_match(espn, today):
    espn(**{"eng.1/news": {"articles": [article("United sack the manager", "2026-12-22T09:00Z", [UNITED]), article("United fans on the defeat", "2026-12-21T01:00Z", [UNITED])]}})
    assert [one["key"] for one in sources.items([])] == [GAME]
    (club,) = sources.items([f"{GAME} 2026-12-21"])
    assert (club["key"], club["title"], club["event"], club["score"]) == ("soccer/eng.1:team:360", "United sack the manager", None, "") and club["made_before"].startswith("2026-12-21: ")
    later = article("United hire another", "2026-12-22T10:00Z", [UNITED])
    assert headlines(club) == {"United sack the manager"}   # what came before the episode is the old story
    assert headlines(sources.items([f"{GAME} 2026-12-22"])[0]) == {"United sack the manager"}   # news from later that day
    assert sources.items([f"{GAME} 2026-12-21", "soccer/eng.1:team:360 2026-12-22"]) == [] == sources.items([GAME])   # made too; no day to count from
    espn(**{"eng.1/news": {"articles": [article("United sack the manager", "2026-12-22T09:00Z", [UNITED]), later]}})
    assert [(one["title"], [news["headline"] for news in one["news"]]) for one in sources.items([f"{GAME} 2026-12-21"])] == [("United hire another", ["United hire another", "United sack the manager"])]


# ---------------------------------------------------------------- the list

def order(*stories, chosen=()):
    """The keys in the list, with these numbers chosen by the model."""
    listed = list(stories)
    return [one["sources"][0]["key"] for one in sources.arrange([topics.story([n], listed) for n in chosen], listed, [])]


def test_american_stories_come_last_and_are_few():
    stories = [story("a", "NFL"), story("b", "NBA"), story("c", "Formula 1"), story("d", "World football", "New USMNT coach"), story("e", "Premier League"), story("f", "NHL")]
    assert order(*stories) == ["c", "e", "a", "b"]
    assert order(*stories, chosen=[1, 2, 6, 5]) == ["e", "c", "a", "b"]   # the model's first choice is moved down, and the list filled up
    assert order(story("a", "NFL")) == ["a"] and order() == []


def test_cricket_is_never_the_daily_story_unless_it_is_all_there_is():
    assert order(story("c1", "Cricket"), story("c2", "Cricket"), story("f1", "Formula 1"), story("epl", "Premier League")) == ["f1", "c1", "c2", "epl"]
    assert order(story("c1", "Cricket"), story("nba", "NBA")) == ["c1", "nba"]


def test_a_list_has_eight_stories_and_each_is_one_candidate():
    many = [story(f"k{n}", "Golf") for n in range(12)]
    (first, *rest) = sources.arrange([topics.story([3, 4], many, "T", {"angle": "a"})], many, [])
    assert first["items"] == [3] and [one["key"] for one in first["sources"]] == ["k2"] and first["title"] == "T" and first["angle"] == "a"
    assert [one["items"] for one in rest] == [[1], [2], [4], [5], [6], [7], [8]] and set(first) == {"items", "title", *topics.PITCH, "sources"}


def test_the_model_sees_the_candidates_and_its_angles_reach_the_issue(espn, today, monkeypatch):
    monkeypatch.setenv("OLLAMA_API_KEY", "test")
    asked = []
    answer = {"stories": [{"items": [99], "title": "Nope"}, {"items": [1], "title": "Bottom at Christmas", "why": "w", "angle": "a", "hook": "H", "joke": "j"}]}
    monkeypatch.setattr(llm, "chat_json", lambda prompt, *more: asked.append(prompt) or answer)
    found = topics.suggest(SHOW, sources.items([]), [])
    assert [one["title"] for one in found] == ["Bottom at Christmas", "Chelsea sign a striker"]   # its choice first, then topped up
    candidates = json.loads(asked[0].split("Candidates:\n")[1])
    assert [one["n"] for one in candidates] == [1, 2] and set(candidates[0]) == {"n", "league", "teams", "score", "title", "summary", "news"}
    body = topics.markdown(SHOW, TODAY, found, ("en", "zh"))
    assert "*Premier League* · Manchester United 2, Arsenal 3 (FT)" in body and "**Comedy angle:** a" in body and "language: **All**" in body
    assert "- **Story:** Chelsea sign a striker." in body and body.count("- **Story:**") == 1 and body.count("(<https://www.espn.com/x>)") == 3
    picked = topics.pick(SHOW, body, 1, (), "")
    assert picked["topic"]["sources"][0]["key"] == GAME and picked["languages"] == ["en", "zh"] and picked["episode"] == "2026-12-22-bottom-at-christmas"


def test_the_prompt_shows_six_news_and_the_match_already_made():
    news = [{"headline": f"H{n}", "description": "d"} for n in range(9)]
    (one,) = json.loads(prompts.topics([story("a", "Golf", news=news, made_before="2026-12-21: The match")]).split("Candidates:\n")[1])
    assert one["news"] == [f"H{n}: d" for n in range(6)] and one["made_before"] == "2026-12-21: The match" and '"made_before"' in prompts.TOPICS


def test_links_are_safe_and_a_story_without_news_has_none():
    one = {"angle": "a", "sources": [story("a", "Golf", news=[{"headline": "A [b] <c>", "description": "", "url": "https://e.com/1"}, {"headline": "x", "url": "javascript:1"}])]}
    assert sources.below(one) == r"- **Sources:** [A \[b\] \<c\>](<https://e.com/1>)" and sources.below({"angle": "a", "sources": [story("a", "Golf")]}) == ""
    assert sources.above(one) == "*Golf*" and sources.above({}) == ""


# ---------------------------------------------------------------- the facts

def summary(completed=True, **article):
    return {"header": {"competitions": event(completed)["competitions"]}, "article": article, "keyEvents": [
        {"type": {"text": "Goal"}, "text": "Goal! Arsenal 1", "clock": {"displayValue": "7'"}}, {"type": {"text": "Substitution"}, "text": "On comes a man"}],
        "boxscore": {"teams": [{"team": {"displayName": "Arsenal"}, "statistics": [{"name": "totalShots", "displayValue": "18"}, {"name": "x", "displayValue": "1"}]}]}}


def row(name, kind="team", **stats):
    return {kind: {"displayName": name}, "stats": [{"name": key, "displayValue": value} for key, value in stats.items()]}


TABLE = {"children": [{"name": "Table", "standings": {"entries": [
    row(name, rank=rank, points=points, gamesPlayed="16", wins="2", ties="5", losses="9", pointsFor="14", pointsAgainst="30") for name, rank, points in (("Manchester United", "20", "11"), ("Arsenal", "1", "40"))]}}]}
SCHEDULE = {"team": {"displayName": "Manchester United"}, "events": [event() | {"competitions": [event()["competitions"][0] | {"competitors": [
    side("home", "359", "Arsenal", {"displayValue": "3"}), side("away", "360", "Manchester United", "2")]}]}, event(completed=False)]}
PICKED = {"title": "T", "sources": [story(GAME, "Premier League", event="401879204", team="360", news=[
    {"headline": "H", "description": "D.", "published": "2026-12-21T10:00", "id": "1", "url": "https://www.espn.com/h"}, {"headline": "gone", "description": "", "published": "2026-12-20T10:00", "id": "2"},
    {"headline": "clip", "description": "", "published": "2026-12-20T10:00", "id": ""}])]}


def test_the_fact_sheet_of_a_match(espn, capsys):
    espn(**{"summary?event=401879204": summary(headline="United sink", story="<p>A &amp; B.</p><p>Police were called.</p>"), "standings": TABLE, "360/schedule": SCHEDULE,
            "news/1": {"headlines": [{"story": "<p>Ferrari won 1 race.</p><p>He was charged by police.</p><p>He won on Centre Court.</p>"}]}, "news/2": OSError("404")})
    sheet = write.collect(SHOW, PICKED, "")
    assert sheet["games"] == [{"id": "401879204", "league": "Premier League", "date": "2026-12-20", "home": {"name": "Arsenal", "score": "3"}, "away": {"name": "Manchester United", "score": "2"}, "status": "FT"}]
    assert [(section["title"], section["lines"]) for section in sheet["sections"]] == [
        ("The match", ["Premier League, 2026-12-20: Manchester United 2, Arsenal 3 (FT)"]), ("Arsenal 3, Manchester United 2: key moments", ["7' Goal! Arsenal 1"]),
        ("Match statistics", ["Arsenal: shots 18"]), ("Match report: United sink", ["A & B."]), ("News", ["2026-12-21 H: D.", "2026-12-20 gone", "2026-12-20 clip"]),
        ("Article: H (2026-12-21)", ["Ferrari won 1 race.", "He won on Centre Court."]),
        ("Standings", ["1. Arsenal: played 16, won 2, drawn 5, lost 9, goals 14-30, 40 points", "20. Manchester United: played 16, won 2, drawn 5, lost 9, goals 14-30, 11 points"]),
        ("Manchester United: results this season", ["2026-12-20: Arsenal 3, Manchester United 2"])]
    assert [one["title"] for one in sheet["sources"]] == [section["title"] for section in sheet["sections"]] and sheet["sources"][5]["url"] == "https://www.espn.com/h"
    assert sheet["story"]["title"] == "T" and "soccer/eng.1" in sheet["source"] and capsys.readouterr().out.count("::warning") == 1   # the article that failed


def test_a_sensitive_headline_of_the_report_is_blanked(espn):
    espn(**{"summary?event=401879204": summary(headline="Arrest after the match", story="<p>It was cold.</p>")})
    assert "Match report: " in [section["title"] for section in sources.facts(PICKED)["sections"]]


def test_a_match_that_is_not_over_is_told_from_its_news_only(espn):
    espn(**{"summary?event=401879204": summary(completed=False)})
    sheet = sources.facts(PICKED)
    assert sheet["games"] == [] and [section["title"] for section in sheet["sections"]] == ["News"]
    with pytest.raises(ValueError, match="no result yet"):
        sources.facts({"sources": [PICKED["sources"][0] | {"news": []}]})


def test_a_summary_that_fails_leaves_the_news(espn):
    espn(**{"summary?event=401879204": OSError("no answer"), "standings": OSError("none"), "schedule": OSError("none")})
    assert [section["title"] for section in sources.facts(PICKED)["sections"]] == ["News"]


def test_cricket_has_no_table_and_a_pick_without_a_story_is_refused(espn):
    espn(**{"standings": TABLE})
    news = [{"headline": "H", "description": "", "published": "2026-12-21T10:00", "id": ""}]
    titles = lambda key: [section["title"] for section in sources.facts({"sources": [story(key, "x", news=news)]})["sections"]]
    assert titles("cricket/8039:news:1") == ["News"] and titles("golf/pga:news:1") == ["News", "Standings"]
    for broken in ({}, {"sources": "x"}, {"sources": [5, {}]}):
        with pytest.raises(ValueError, match="no ESPN data"):
            sources.facts(broken)


def test_tables_without_points_and_the_formula_one_table():
    drivers = sources.table({"children": [{"name": "Driver Standings", "standings": {"entries": [row("B", "athlete", rank="2", championshipPts="10"), row("A", "athlete", rank="1", championshipPts="20")]}}]})
    assert drivers == ["Driver Standings: 1. A: 20 points", "Driver Standings: 2. B: 10 points"]
    east = sources.table({"children": [{"name": "East", "standings": {"entries": [row("Low", winPercent=".3", wins="3", losses="7"), row("Odd", winPercent="-", wins="0", losses="0"),
                                                                                 row("High", winPercent=".7", overall="7-3", streak="W2")]}}]})
    assert east == ["East: High: record 7-3, streak W2", "East: Low: won 3, lost 7", "East: Odd: won 0, lost 0"]

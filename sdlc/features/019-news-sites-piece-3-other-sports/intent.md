<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/news-sites.md#rules-for-every-piece,docs/news-sites.md#facts-the-plan-must-not-guess,docs/news-sites.md#done,docs/news-sites.md#piece-3@4fc1c1f -->
# Intent: Other sports sites for Bounce Back

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
Bounce Back can only use ESPN for its sports news, so stories covered by other sports sites are invisible and the show is tied to a single source. The owner cannot add a sports news feed without changing code, and pausing ESPN would otherwise leave the show with no usable news. This narrows the daily list and makes the show less resilient.

## Outcome
In `shows/sports-daily/`, Bounce Back can read sports RSS and Atom feeds beside ESPN: feed items become their own stories and fact blocks, sensitive items stay out, and the show names the active sites it is using. ESPN can be paused without being removed, and today's ESPN-only file still produces the same stories and output. The owner can add a sports feed that carries article text, and the README explains how.

## Done when
- A site of type `"feed"` is accepted with its own name, key, URL and Safe Mode-like id/skip/active settings plus `american`; key `espn` is refused, ESPN may be paused but not removed, and no feed site is added to today's file, so today's stories and output are unchanged.
- Feed RSS/Atom items since yesterday become stories with key `<site key>:news:<id>`, path the site's key, league the site's name, no match or team, a first-paragraph summary cut to 300 letters at a word, one entry in `news`, and sensitive items are left out by title and by summary; the run page says how many stories each feed site gave.
- An item needs 90 words of text, a feed that answers with none gets a clear warning, and feed stories go through `items`, `arrange`, `mark` and `facts`.
- A feed story's facts use "News" and "Article: <headline> (<day>)", with non-sensitive feed paragraphs up to 16; a story that has left the feed raises a clear `ValueError`; feed articles are not joined to ESPN match stories, and ESPN is not asked for a table.
- The plate and Chinese prompt name the active sites, two at most then "and others" / "等", and do not change with today's file; `facts_intro` and its test say "新闻网站的英文原文" instead of the ESPN-only phrase; and the README explains adding a site and that its feed must carry article text.
- The existing tests still pass.

## Not in scope
Adding an actual feed site to `sources.json` now, removing ESPN from the file, reading article web pages, requiring keys or passwords, merging a feed article with ESPN's story about the same match, making ESPN provide a table, and changing the engine, workflows, committed episodes or the stage.

## Open questions
None. The approved design fixes the feed fields, story and fact shape, text behaviour, and that no new feed site is added now.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/news-sites.md#rules-for-every-piece`
- `docs/news-sites.md#facts-the-plan-must-not-guess`
- `docs/news-sites.md#done`
- `docs/news-sites.md#piece-3`


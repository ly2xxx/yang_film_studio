# Quality control: 002-field-snail

Verdict: needs author

The story still reads clearly in 13 panels: a sunny day out, a snail picked from the paddy, a secret stew that drains away in the bowl, the sister possessed ("中计啦！"), and the family luring the creature into a jar. The narration is English, 10 to 25 words a panel, and all three dialogue lines have English glosses. This build adds a Cast page after the title page, so the book now has 15 pages.

## Changes made

- Drew the character kit, shared in `cards/kit/`: `sister.svg`, `brother.svg`, `parents.svg` and `field-snail.svg`. Each one uses the colours and ink outlines of the existing illustrations: the sister in coral with shoulder-length hair, the brother in blue with his day-trip backpack, the parents grey-haired in sun hats, and the snail shown both as a brown field snail and as the pale creature with antennae. All four pass the engine's kit check, and the book shows them on the new Cast page.
- Added two notes for the author to `questions.md` (`qc-1`, `qc-2`), on the possessed sibling and where the creature is.
- No text changes: the narration and glosses needed no fixes this time.
- The caption gap is fixed. On the illustrated pages with dialogue (12, 14 and 15), the first dialogue line now sits clear of the caption box.

## Findings for the author

1. **15 open questions in `films/002-field-snail/questions.md`.** These are 13 from the book and the two notes above. The ones that matter most:
   - `4-9c36b4`: do the parents help in scene 4, or do the siblings hide it from them?
   - `4-b544d9`: who says 封住！ and 别再祸害人间！?
   - `qc-1`: the brother or the sister as the one possessed.
   - `qc-2`: where the creature is in scene 3.
   Answer after `Answer:` and rerun from `script`.
2. **Four questions you can skip.** `1-c36560`, `2-c36560`, `3-c36560` and `4-c36560` come from each scene's header line, "unsure words are marked [guess: …]". That line explains the marker; it isn't a guess. Answer `keep` to clear them. (Engine follow-up: skip the marker's own explanation.)
3. **Scene 4 has no drawing.** Its sketch is text only, so all three scene 4 panels reuse the written page; the illustrations stand in for now.
4. **The snail's card has no `name`.** The Cast page labels it `field-snail`. Adding `name: Field snail` to `cards/props/field-snail.md` would give it a proper label.

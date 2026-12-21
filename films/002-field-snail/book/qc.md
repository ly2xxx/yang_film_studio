# Quality control: 002-field-snail

Verdict: needs author

The story reads clearly in 13 panels and the turn into horror lands: a sunny day out, a snail picked from the paddy, a secret stew that drains away in the bowl, the sister possessed ("中计啦！"), and the family luring the creature into a jar. All 13 narration lines are English, 10 to 25 words, with no Chinese characters, and all three dialogue lines have English glosses.

## Changes made

- Drew one illustration per panel, 13 in all, in `book/illustrations/` (1-p1 to 4-p3). They follow the cards:
  - The sister has shoulder-length black hair; the brother has short hair and a day-trip backpack; the parents are grey-haired and wear sun hats.
  - The snail is brown with a dark spiral shell. The creature is a pale, hand-sized shape with two antennae and a small face.
  - Following the ink-thriller style card, scene 1 is sunny greens and blues; scenes 2 to 4 are a dark kitchen under one hanging lamp.
  - There is no gore: the horror stays in faces, shadows and the creature.
- 1-p2 narration: "the younger woman" became "the sister", so the reader knows who finds the snail.
- 3-p3 narration: removed "Its motive stays hidden.", which came from the notebook's planning note 目的可以再议 ("the motive is still open"), not from the story. It now reads "…appears beside her, watching him."
- 4-p1 narration: "The parents hold the line" became "The parents stand guard", which is clearer for a picture of people around a table.

## Findings for the author

1. **Which sibling is possessed.** The scene 3 sketch labels the possessed figure 变异的哥（帅） (the brother, mutated), and the notes add 这里性别可以交换 (the roles can be swapped). The script chose the sister. Keep it if intended; otherwise swap the speakers in 3-p2 and 4-p3 and the pronouns in scene 3.
2. **Where the creature is.** In 3-p3 the creature appears beside the sister, but in 4-p2 it slides out of her body. Decide whether scene 3 shows it outside her (a second creature, or a glimpse of what is inside) or only in her face.
3. **The parents in scene 4.** The transcription reads 兄妹在父母帮助下 ("the siblings, with their parents' help"), but the line is marked hard to read. The middle word could be 瞒着 ("hiding it from"), which fits scene 2's secrecy and would leave the parents out of the trap. Please confirm.
4. **Dialogue speakers are guesses.** The notebook doesn't say who says 封住！ and 别再祸害人间！; the script gives them to the brother and the sister.
5. **Scene 4 has no drawing.** Its sketch is text only, so all three scene 4 panels reuse the written page. The illustrations stand in for now.
6. **Layout (engine).** On illustrated pages the first dialogue line sits 8 pt below the caption box and touches its border (pages 10, 12 and 13). The fix (ly2xxx/.vdlc-films#105) wasn't merged when this book was built; rebuilding after it merges will correct those pages.

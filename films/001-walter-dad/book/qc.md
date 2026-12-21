# Quality control: 001-walter-dad

Verdict: needs author

This is a rebuild with the current engine. The story reads clearly in 14 panels: Dad's news falls flat at dinner, the bus ride turns into a golden longboard daydream through ginkgo trees, into the tower, past security and up the escalator, and the lift opens on the grey office and a flat "Hi dummy". The book stage's layout check found no problems. On pages 2 and 14 the dialogue now sits clear of the caption box, which the earlier build did not. All 14 illustrations from the first QC are in place.

## Changes made

- outro-p1 narration: "Title card: Everyone has a dream." → "Back at his desk, Dad sits alone among the quiet rows of screens. Everyone has a dream." The new narration check flagged "title card" as a planning note. The new line describes the outro illustration and keeps the closing line.

## Findings for the author

1. **The title is the board's working name.** The book takes its title from the title node of `story.canvas`, which reads "# 001 walter-dad · story board", so the book is called "001 walter-dad" and the PDF is `001-walter-dad.pdf`. (The first QC wrongly said the canvas had no title node.) Change that heading to the story's title, for example "Everyone Has a Dream" from the ending line 每个人都有一个梦想！, and rerun from the script stage. A script rerun rewrites the narration, so this QC's fix would need repeating; the script stage now asks Ollama to rewrite planning notes by itself.
2. **"Hi dummy" is a guess.** The scene file marks both co-worker lines (4-p2) as a guess from the sketch; they could be a name such as "Danny". Please confirm.
3. **Which figure is Dad is a guess.** In the scene 1 sketch it isn't clear whether Dad is the left or the right figure. The script and the illustrations put him at the left end; the scene file guessed the right.
4. **The outro picture is a guess.** The notebook gives only the line, so "Dad at his desk" is a guess, and the new narration follows it.
5. **The sponsor emblem is a placeholder.** The bag's emblem and the rooftop billboard use a yellow chevron because the prop card still says "Emblem: TODO". Replace it once the sponsor's mark is known.

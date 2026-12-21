# Quality control: 001-walter-dad

Verdict: needs author

The story reads clearly in 14 panels: Dad's news falls flat at dinner, the bus ride turns into a golden longboard daydream through ginkgo trees, into the tower, past security and up the escalator, and the lift opens on the grey office and a flat "Hi dummy". All 14 narration lines are English, 9 to 25 words, with no Chinese characters, and every dialogue line has an English gloss.

## Changes made

- Drew one illustration per panel, 14 in all, in `book/illustrations/` (1-p1 to outro-p1). They follow the cards:
  - Dad wears plain pale office clothes in every panel.
  - The bag is one soft teal bag with a yellow chevron. It hangs on his shoulder in reality, becomes a backpack in the daydream and is dragged low in scene 4.
  - Reality scenes (1, 2A, 4) are cool grey; the daydream (2B, 3) and the outro are warm gold, as the style card asks.
- 3-p2 narration: "He bursts through the doors mid-ride, bag front and centre—like a “Bag ad.”" became "He bursts through the doors mid-ride, the bag front and centre like an advert for it." The old line quoted the sketch's production note ("Bag 广告") as if it were story text.

## Findings for the author

1. **The title is a fallback.** The book's title is "001 walter-dad", the folder name, because `story.canvas` has no title node (the board was made by hand before the engine read one). The PDF is therefore `001-walter-dad.pdf`. Add a title node to the canvas, a `# <title>` line followed by the logline, and rerun from the script stage. The ending line 每个人都有一个梦想！ ("Everyone Has a Dream") would make a good title. A script rerun rewrites the narration, so this QC fix would need repeating.
2. **"Hi dummy" is a guess.** The scene file marks both co-worker lines (4-p2) as a guess from the sketch; they could be a name such as "Danny". Please confirm.
3. **Which figure is Dad is a guess.** In the scene 1 sketch it isn't clear whether Dad is the left or the right figure. The script and the illustrations put him at the left end; the scene file guessed the right.
4. **The outro picture is a guess.** The notebook gives only the line, so the script's "Dad at his desk" is a guess. The illustration leaves the lower third clear for the title text.
5. **The sponsor emblem is a placeholder.** The bag's emblem and the rooftop billboard use a yellow chevron because the prop card still says "Emblem: TODO". Replace it once the sponsor's mark is known.
6. **Layout (engine).** On illustrated pages the first dialogue line sits only 8 pt below the caption box, so it touches the box's border (pages 2 and 13). The engine fix is in progress (ly2xxx/.vdlc-films#103). If this book was rebuilt before that fix merged, a rebuild after the merge will correct it.

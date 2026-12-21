# Quality control: 001-walter-dad

Verdict: needs author

The book still reads clearly in 14 panels: Dad's news falls flat at dinner, the bus ride turns into a golden longboard daydream through ginkgo trees, into the tower, past security and up the escalator, and the lift opens on the grey office and a flat "Hi dummy". I looked at every page. No text overlaps, is cut off or runs past the margin, each narration matches its sketch, its illustration and its scene's Action, and the names stay the same throughout. This is a sketch draft: the pictures are the notebook sketches.

## Changes made

- 3-p2 narration: "the bag front and centre like an advert for it." → "the bag front and centre like an advert."
- Kit drawn for dad-v2 and bag-chevron (`cards/kit/`), from the shapes and colours the illustrations already use: Dad in the light blue-grey shirt and slate trousers with the teal computer bag, and the bag in both its forms, the shoulder computer bag and the sporty backpack, with the same chevron. The book now has a Cast page after the title page.
- Illustrations: all 14 from the earlier quality control are kept; none needed redrawing.
- Added one author note, qc-1 (the sponsor emblem), to `questions.md`.

## Findings for the author

1. **The title is the board's working name.** The book is called "001 walter-dad" because the title node of `story.canvas` reads "# 001 walter-dad · story board". Answer the `title` question, or change that heading (for example to "Everyone Has a Dream", from 每个人都有一个梦想！), then rerun from the script stage.
2. **"Hi dummy" is a guess** (4-p2): it could be a name such as "Danny". See questions 4-816c68 and 4-bb8bf0.
3. **Which figure is Dad is a guess** in the scene 1 sketch. The script and illustrations put him at the left end; the scene file guessed the right. See question 1-834a6a.
4. **The outro picture is a guess**: the notebook gives only the line. See question outro-36f977.
5. **The sponsor emblem is a placeholder** (yellow chevron) on the bag, its kit and the billboard. See question qc-1.
6. **The bag card has no `name`**, so the Cast page labels it "bag-chevron". Add a `name:` line (for example `name: The bag`) to the front matter of `cards/props/bag-chevron.md`.
7. **The bag is worn on the chest in 3-p2**, but the bag card says the sports form is worn on his back while riding. The narration ("front and centre like an advert") matches the picture; decide which you want before video work.

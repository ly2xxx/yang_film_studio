# yang_film_studio

Yang's film studio for the vdlc (video lifecycle) project: the cards, notebook
sketches, story canvases and picture books. Open this folder as a vault in Obsidian.

**New here?** Watch [how this studio works](docs/explain/yang-film-studio-for-developers.mp4), a cartoon for a new developer (1:50, with
sound), or read [the page that goes with it](docs/explain/README.md), which links every statement to the code.

The code that turns a storyboard into a picture book lives in the engine
repository, [`ly2xxx/.vdlc-films`](https://github.com/ly2xxx/.vdlc-films). This
repository holds only content plus short caller workflows that run the engine on the
films here: `.github/workflows/vdlc-book.yml` for picture books,
`.github/workflows/vdlc-cartoon.yml` for cartoons made from finished books, and
`.github/workflows/vdlc-explain.yml` for a guide on how this repository works.

## What's in here

- `cards/`: reusable cards shared by every film.
  - `characters/`, `props/`, `styles/`: who and what appears, and the look.
  - `rules/ip-blocklist.md`: names and brands the pipeline must never use.
  - `refs/`: reference sheets, added by runs that use Gemini.
- `films/<nnn-name>/`: one folder per film.
  - `story.canvas`: the story board (JSON Canvas, opens in Obsidian).
  - `scenes/*.md`: one card per scene.
  - `sketches/*.jpg`: the notebook sketch crops; `sources/*.jpg`: the original
    notebook photos.
  - `book/`: script, pictures, `book.pdf` and `book.json`, once a run has finished.
  - `cartoon/`: who speaks, the lines, the acting and a still of each picture, once a
    cartoon has been started. The video is never committed; the pull request links it.
- `shows/tech-daily/`: Safe Mode, a daily cartoon stand-up show about technology. Its [README](shows/tech-daily/README.md) says how it runs.
- `docs/explain/`: how this repository works, once a guide has been made: a page, and the words of two short cartoon films. An issue
  labelled `vdlc-explain` makes or renews it; its pull request says how to change it and get the videos.

Film `001-walter-dad` is here, with its canvas, six scenes and sketches.

## One-time setup

Do these once, in **this repository's** Settings (not the engine's). Each step
links to the right page.

1. **Secret `OLLAMA_API_KEY`** (required). Create a key at ollama.com → Settings →
   Keys, then add it under
   [Settings → Secrets and variables → Actions](https://github.com/ly2xxx/yang_film_studio/settings/secrets/actions)
   → New repository secret. It pays for the canvas, the script and the picture checks.
2. **Secret `GEMINI_API_KEY`** (optional), on the same page, from Google AI Studio.
   With it, Gemini draws reference sheets and scene pictures (paid per image).
   Without it, every run is a free **sketch draft** that uses the notebook sketches
   as the pictures.
3. **Environment `vdlc-review`**:
   [Settings → Environments](https://github.com/ly2xxx/yang_film_studio/settings/environments)
   → New environment → name it `vdlc-review` → tick **Required reviewers** and add
   yourself → Save protection rules. This makes each ✋ step wait for your approval.
   (Required reviewers need this repository to stay public on a free plan.)
4. **Pull request permission**:
   [Settings → Actions → General](https://github.com/ly2xxx/yang_film_studio/settings/actions)
   → Workflow permissions → tick **Allow GitHub Actions to create and approve pull
   requests** → Save. The last step opens a pull request with the book.
5. **Label `vdlc`**: [Issues → Labels](https://github.com/ly2xxx/yang_film_studio/labels)
   → New label `vdlc`, and `vdlc-cartoon` for cartoons. Needed only to start runs from
   issues.
6. **Optional variables** (Secrets and variables → Actions → Variables). Each falls
   back to its default when unset:

   | Variable | Default | What it sets |
   | :-- | :-- | :-- |
   | `VDLC_TEXT_MODEL` | `deepseek-v4.1-flash:cloud` | Ollama model that writes the script |
   | `VDLC_VISION_MODEL` | `qwen3-vl:235b-cloud` | Ollama model that reads sketches and checks pictures |
   | `VDLC_IMAGE_MODEL` | `gemini-nano-banana-2.1` | Gemini image model |
   | `VDLC_MAX_IMAGES` | `40` | Most Gemini image calls per pictures run; use `10` for a first run |

The engine repository must stay **public**, so runs here can read its code.

With Claude Code, the `vdlc-github` plugin can check all of this for you:
`/plugin marketplace add ly2xxx/vdlc-plugin`, `/plugin install vdlc-github@vdlc`,
then ask for `vdlc-github-setup`.

## Make a picture book

**From the Actions tab**: Actions → **VDLC Picture Book** → Run workflow, then fill in:

- `film`: the folder name under `films/`, for example `001-walter-dad`.
- `start`: the stage to start from (`auto` runs everything that is missing).
- `force`: redo a stage even if its output exists.
- `image_backend`: `auto` (Gemini if the key is set, else sketch draft), `gemini`
  or `sketch`.

**From an issue**: open an issue labelled `vdlc` whose body has a line
`film: 001-walter-dad` (and optionally `image_backend: sketch`).

**With Claude Code**: ask `vdlc-github-book` to make the picture book for a film.

The run goes through these jobs, each shown as `book / …`:

1. Canvas from the sketch → ✋ Review canvas
2. Ollama writes the script → ✋ Review script
3. Reference sheets → ✋ Review sheets
4. Scene pictures + consistency check
5. Book PDF
6. ✋ Open the pull request

At each ✋ step, look at the files on the branch `vdlc/<film>`, then approve or
reject the step on the run page. Every stage writes its report into the run's
summary. The last step opens a pull request from `vdlc/<film>` into `main` and
attaches the PDF as the `book-pdf` artifact. Merge it to keep the book.

## Make a cartoon from a finished book

When a film's `book/` is on `main`: Actions → **VDLC Cartoon** → Run workflow with the
film's folder name, or an issue labelled `vdlc-cartoon` with a line `film: 002-field-snail`.
With Claude Code, ask `vdlc-github-cartoon`.

The run adds a few spoken lines to the book's words, plans the acting, and opens a pull
request with the numbered lines and a still of each picture. Reply there:

| Reply | What happens |
| :-- | :-- |
| `/line 3 New words.` or `/line 3 drop` | changes or removes line 3; several rows in one reply are fine |
| `/lines make Mum funnier` | writes all the added lines again |
| `/acting` | plans the camera and the movements again |
| `/film` | records the voices, makes the video and links it, to download for 30 days |

Nothing is recorded or filmed before `/film`. Only an owner, a member or a collaborator is
heard. It uses the secret `OLLAMA_API_KEY` and nothing that is paid for.

## Add a new film

1. Create `films/<nnn-name>/sources/` and put the notebook photos there, or draw the
   board yourself as `films/<nnn-name>/story.canvas` with `scenes/` in Obsidian.
2. Add any new characters, props or styles under `cards/`.
3. Run the workflow with `film: <nnn-name>`. Stage 1 builds the canvas, scene cards
   and sketch crops from the photos when there is no canvas yet.

## Keep it light

Pictures are JPEG only. `.gitignore` keeps `*.png`, `*.mp4`, `*.mov` and `*.wav` out
of git, so video and audio never go in this repository.
The one exception is the guide's film for a new developer, in `docs/explain/`.

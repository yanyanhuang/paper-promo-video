---
name: paper-promo-video
description: Make a silent, deterministic HTML motion-graphics promo video (1920x1080, 60 fps, seamless loop) announcing a research paper or preprint on X or other social media, iterated with PNG stills and rendered with headless Chrome + ffmpeg. Use when the user asks for a paper/preprint promo, teaser, announcement video, or motion graphics for a publication, or wants to change one made this way.
---

# Paper promo video

A short silent video (about 2 minutes) that sells one paper to a scrolling audience: a hook, the problem, the method
shown through one real worked example, where it applies, the key results, the paper's title. It is one `index.html`
whose `render(t)` is a pure function of time, plus `assets/`, `render.py` and a `README.md` that records where every
number and image came from. The engine is distilled in `reference/engine.md`.

## Ground rules

1. **Stills only while iterating.** Rendering the full video is slow and memory-heavy; do it only when the user asks.
   Check work with `python3 render.py --stills t1,t2,…` and contact sheets (`montage … -tile 4x -geometry 480x270+4+4`).
2. **Numbers are true to the paper; wording is promotional.** On screen, prefer punchy phrasing ("N× faster",
   "cheaper to run", "stronger than the standard") over manuscript precision, and do not highlight weaknesses (no
   markers on second places, no caveat labels). Record the exact paper wording, caveats and provenance in the README.
   Mention a wording risk at most once, briefly, then follow the user's call.
3. **Real data and real images wherever possible.** Real figures, real example inputs, values traced from the paper's
   vector figures (see engine.md, gotchas). Anything illustrative is labelled "illustration" on screen in small type
   and explained in the README.
4. **Never drop content on your own judgment.** Proposing to cut or merge a page is fine; deleting it is the user's
   decision.
5. **Analysis requests get analysis, then wait.** When asked to review structure, results or transitions, give a
   ranked, concrete proposal (what, where in the video, why) and implement after the go-ahead. Small, clearly scoped
   requests are just done.
6. **Language.** Reply in the user's language; on-screen text in the language of the target audience (English for X
   unless told otherwise).
7. **Housekeeping.** Back up `index.html` to a scratch location before each change (`index.before-<change>.html`),
   delete stills, contact sheets and temporary scripts afterwards, and leave no Chrome running. Keep the README's
   structure table (video times) and duration current.

## Story structure

| part | content | notes |
|---|---|---|
| cover (= thumbnail, frame 0) | one-sentence claim beside a hero visual of the method on a real example | the video ends on this exact frame |
| the problem | what everyone has vs what is missing or too costly, shown with real examples | follow one concrete example through the video |
| the question | the size of the search or design space; the question the paper answers | |
| identity | logo burst, name, one-line slogan | |
| method | one real worked example, step by step, under a small persistent HUD (progress ring + step label) | each step holds still once its content has arrived |
| scope | where the method is applied: datasets, scale, settings | big counters |
| results, 2–3 groups | one claim per page: eyebrow (dataset · metric), headline, one visual | e.g. quality vs baselines, cost, generalisation, real-world impact |
| outro | logo, name, the paper's exact title, CTA chip ("Preprint · link in thread"), authors | then back to frame 0 |

Results pages:
- Make abstract counts tangible: an animated radar or grid beats "best on 9 of 11".
- Show the baseline next to the result.
- Applied or clinical pages need a small schematic that states the context (what is used today, what the method adds).
- An empty half of a page reads as unfinished.
- Put the strongest, most concrete result first in each group.

## Making it feel premium

- **Every cut is a morph where possible:** one element of the old scene becomes an element of the new one. Examples:
  - one item of a grid grows into the next scene's hero;
  - floating labels collapse into the logo;
  - the logo flies into the HUD;
  - the camera pushes through a grid onto one item, which splits into the compared variants;
  - a detail card pulls back into the full image;
  - bars split into the next chart's bars;
  - data points fly into the outro logo;
  - the outro logo lands on the cover's logo.

  Recipes are in engine.md.
- **Where no morph fits:** use a directional push. The old page lifts 36 px and blurs away while the new page rises 44 px
  out of blur. Overlap the two so there is never an empty frame.
- **Shared context stays put:** consecutive pages with the same eyebrow keep one copy in place. The old title leaves
  before the new one arrives in the same spot; two titles never overlap.
- **One continuous camera:** slow push-ins (scale +3.5 %) that continue across chained pages, plus ambient glows and
  film grain.
- **Pacing by holds:** reading time comes from HOLDS placed at the moment content has fully arrived, not from slower
  motion.
- **Avoid:** plain cross-fades, black or near-empty frames (check stills mid-transition), and double exposures at the
  loop point.

## Workflow

1. Read the paper: the exact title, abstract, key figures and their sources. Collect real assets read-only, and note
   each source in the README as you go.
2. Build scene by scene. After each change, render stills at the moments that matter (content arrival,
   mid-transition). Map scene time to video time with `python3 scripts/vt.py index.html <scene times>`.
3. After timeline changes:
   - check the loop seam (`compare -metric RMSE t00.00.png t<DUR-1/60>.png null:` should be ≈ 0.002);
   - do one regression pass with a still at every hold.
4. Render the final video only on request:
   - `python3 render.py` gives a 1080p60 mp4 with a silent AAC track;
   - `--fps 30 --scale 0.5` gives a quick preview;
   - `--start/--end` renders a segment.

## Files in this skill

- `scripts/render.py`: copy it next to `index.html`. It uses only the standard library, drives headless Chrome through
  the DevTools protocol (`window.seek(t)`, `window.__ready`), and either writes stills or pipes PNG frames to ffmpeg.
- `scripts/vt.py`: converts scene time to video time, reading `SCENE_DUR`, `HOLD_RATE` and `HOLDS` from the page.
- `reference/engine.md`: the page skeleton, helpers, time warp and loop seam, page-chain transition framework, morph
  recipes, and gotchas.

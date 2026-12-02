# paper-promo-video

A Claude Code skill for making a silent, deterministic HTML motion-graphics promo video (1920×1080, 60 fps,
seamless loop) that announces a research paper or preprint, iterated with PNG stills and rendered with headless
Chrome + ffmpeg.

## Install

```bash
git clone https://github.com/yanyanhuang/paper-promo-video.git ~/.claude/skills/paper-promo-video
```

Claude Code picks it up automatically: ask for a promo video for a paper, or type `/paper-promo-video`.

## Contents

- `SKILL.md`: the rules, story structure, transition principles and workflow.
- `reference/engine.md`: page skeleton, helpers, reading-hold time warp, loop seam, page-chain transitions, morph recipes, gotchas.
- `scripts/render.py`: headless Chrome → PNG stills or mp4 (standard-library Python; needs Chrome/Chromium and ffmpeg).
- `scripts/vt.py`: scene time → video time for pages that use reading holds.

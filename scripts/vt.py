#!/usr/bin/env python3
"""Map scene times to video times for a promo page that uses the HOLDS time warp.

  python3 vt.py index.html 13.7,18.9,23.7      # -> video seconds, comma-separated (paste into render.py --stills)

Reads `const SCENE_DUR`, `const HOLD_RATE` and the `const HOLDS = [[at, extra], ...]` table from the page. Each hold
lingers `extra` real seconds at scene time `at` while scene time creeps on at HOLD_RATE, so a scene time s plays at
video time s + (1 - HOLD_RATE) * sum(extra of holds with at < s). Prints DUR on stderr.
"""
import re, sys

src = open(sys.argv[1]).read()
rate = float(re.search(r'const HOLD_RATE\s*=\s*([\d.]+)', src).group(1))
scene_dur = float(re.search(r'const SCENE_DUR\s*=\s*([\d.]+)', src).group(1))
table = src.split('const HOLDS = [', 1)[1].split('];', 1)[0]
holds = [(float(a), float(e)) for a, e in re.findall(r'\[\s*([\d.]+)\s*,\s*([\d.]+)\s*\]', table)]
v = lambda s: s + (1 - rate) * sum(e for a, e in holds if a < s)
print(','.join(f'{v(float(x)):.2f}' for x in sys.argv[2].split(',')))
print('DUR', round(scene_dur + (1 - rate) * sum(e for _, e in holds), 3), file=sys.stderr)

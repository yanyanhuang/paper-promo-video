# Engine reference: a deterministic HTML promo video

Everything below comes from a finished ~2 min, 1080p60 promo. Copy the pieces; adapt names.

## Page skeleton

```html
<div id="stage">                     <!-- 1920x1080, overflow hidden, dark background -->
  <div class="glow" id="g1"></div> … <!-- ambient radial glows, periodic in DUR -->
  <section class="scene" id="sCover">…</section>  <!-- one <section> per scene, opacity driven by render() -->
  <section class="scene" id="sProblem">…</section>
  …
  <section class="scene" id="sRes">
    <div class="abs beat" id="bA1" style="inset:0">…</div>   <!-- results pages ("beats") -->
    …
  </section>
  <section class="scene" id="sOut">…</section>
  <canvas id="fxCv"></canvas>        <!-- global effects layer above all scenes: particles, flashes -->
  <canvas id="grain"></canvas>       <!-- film grain, opacity .06 -->
  <div id="chapter"></div> <div id="mark"></div> <div id="prog"></div>   <!-- "02 — Method", corner logo, progress bar -->
</div>
<div id="ctl">…</div>                <!-- preview controls (play/pause/scrub), removed when ?render=1 -->
```

Fonts: Inter Display (headlines, 600, negative letter-spacing), Inter (body), JetBrains Mono (eyebrows, uppercase,
letter-spacing .2em). Palette: background #05060b, ink #eef0f7, dim rgba(238,240,247,.62); accent gradient text
`linear-gradient(90deg,#a99bff,#6aa2ff 50%,#46e6c8)` with background-clip:text (pad `.w.gw` by .2em for descenders).
Sizes are for phones (the feed shows the frame at ~1/5): h0 112, h1 96, h2 72, h3 54, lead 38, eyebrow 22 px.

## Helpers

```js
const $ = id => document.getElementById(id);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, p) => a + (b - a) * p;
const prog = (t, a, b) => clamp((t - a) / (b - a));          // works with a > b too (decreasing ramps, e.g. on log zoom)
const E = {
  out: p => 1 - Math.pow(1 - p, 3), out5: p => 1 - Math.pow(1 - p, 5),
  inOut: p => p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2,
  expo: p => p >= 1 ? 1 : 1 - Math.pow(2, -10 * p),          // counters
  back: p => { const c = 1.6; return 1 + (c + 1) * Math.pow(p - 1, 3) + c * Math.pow(p - 1, 2); },   // pills popping
};
const env = (t, a, b, din = .7, dout = .6) => E.out(prog(t, a, a + din)) * (1 - E.inOut(prog(t, b - dout, b)));
function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }   // seeded: never Math.random
function show(el, o) { el.style.opacity = o; el.style.visibility = o <= 0.001 ? 'hidden' : 'visible'; }
function tf(el, { x = 0, y = 0, s = 1, r = 0 } = {}) { el.style.transform = `translate(${x}px,${y}px) scale(${s}) rotate(${r}deg)`; }
```

Word-by-word reveals: give headline elements class `split`; at load, `split(el)` wraps every word in `<span class="w">`
(keeping the gradient class on words inside `.gw`) into `el._w`. Then:

```js
function reveal(el, t, start, { stagger = .055, dur = .75, dy = 30, blur = 12, out = null, outDur = .45 } = {}) {
  el._w.forEach((w, i) => {
    const p = E.out(prog(t, start + i * stagger, start + i * stagger + dur));
    let o = p, y = (1 - p) * dy, b = (1 - p) * blur;
    if (out !== null) { const q = E.inOut(prog(t, out + i * .02, out + i * .02 + outDur)); o *= 1 - q; y -= q * 18; b += q * 8; }
    w.style.opacity = o; w.style.transform = `translateY(${y}px)`; w.style.filter = b > .05 ? `blur(${b}px)` : 'none';
  });
}
```

## Time: scenes, reading holds, loop seam

```js
const SCENE_DUR = 102.4, W = 1920, H = 1080;
const T = { cover: [0, 3.0], problem: [2.6, 14.1], /* … overlapping windows … */ out: [96.4, SCENE_DUR] };
const HOLD_RATE = .1;
const HOLDS = [[4.05, 1.5], /* [scene time when a screen's content has fully arrived, extra real seconds] */];
const DUR = SCENE_DUR + HOLDS.reduce((a, [, e]) => a + e * (1 - HOLD_RATE), 0);
function sceneTime(rt) {   // video seconds -> scene seconds; during a hold scene time creeps at HOLD_RATE (slow push-ins keep moving)
  let acc = 0;
  for (const [at, e] of HOLDS) { const u0 = at + acc; if (rt < u0) break; if (rt < u0 + e) return at + HOLD_RATE * (rt - u0); acc += e * (1 - HOLD_RATE); }
  return rt - acc;
}
const LOOPBACK = 1.0;   // the last second cross-fades into frame 0
function render(rt) {   // PURE function of video time: no state carried between frames
  const ph = 2 * Math.PI * rt / DUR, back = E.inOut(prog(rt, DUR - LOOPBACK, DUR));
  // ambient glows: periodic in DUR (sin/cos of ph × integers) so they return to their t = 0 state
  const t = sceneTime(rt);
  // cover: `const ct = t < 3.2 ? t : 0` and show(sCover, t < 3.2 ? 1 - out : back) → the last frame equals frame 0
  // … one block per scene: `const [a, b] = T.x; show(sec, env(t, a, b, …)); if (t > a - .1 && t < b + .1) { const lt = t - a; … }`
}
```

Tune pacing by moving HOLDS (reading time) rather than stretching animations. Check DUR and boundary times with
`scripts/vt.py`.

## Driver (render.py contract)

```js
const RENDER = new URLSearchParams(location.search).has('render');
const imgsReady = Promise.all([...document.images].map(im => im.decode().catch(() => {})));
window.__ready = false;
Promise.all([imgsReady, document.fonts.ready]).then(() => { render(0); window.__ready = true; });
window.seek = t => new Promise(res => { render(t); requestAnimationFrame(() => requestAnimationFrame(res)); });
if (RENDER) $('ctl').remove(); else { /* fit-to-window, play/pause (space), scrub; render(cur) each rAF */ }
```

Canvases that draw images: draw lazily on first use inside render (`if (!drawn) drawX();`), when images are decoded.

## Results pages ("beats") with chained transitions

```js
const BEATS = [['bA1', 73.7, 75.5], ['bA2', 75.5, 78.5], ['bB', 78.5, 81.5], /* … */];
const CHAIN = { bA1: 'A', bA2: 'A', bB: 'B', bC1: 'C', bC2: 'C' };   // consecutive pages that share an element
// at load: move every child that is not [data-keep] into an inner layer `${id}In`; keep elements stay on the page
BEATS.forEach(([id]) => { const e = $(id), inn = document.createElement('div'); inn.className = 'abs'; inn.style.inset = 0; inn.id = id + 'In';
  [...e.children].filter(c => !c.hasAttribute('data-keep')).forEach(c => inn.appendChild(c)); e.insertBefore(inn, e.firstChild); });
const chainSpan = id => { const B = BEATS.filter(b => CHAIN[b[0]] === CHAIN[id]); return [B[0][1], B[B.length - 1][2] + .3]; };
function beatIO(k, t) {   // inner layer: crossfade inside a chain, push (drift + blur) between chains
  const [id, b0, b1] = BEATS[k], prev = BEATS[k - 1], next = BEATS[k + 1]; let o, y = 0, bl = 0;
  if (prev && CHAIN[prev[0]] === CHAIN[id]) o = E.out(prog(t, b0, b0 + .4));
  else if (!prev) o = E.out(prog(t, b0, b0 + .25));
  else { const q = E.out(prog(t, b0, b0 + .6)); o = q; y = 44 * (1 - q); bl = 10 * (1 - q); }
  if (next && CHAIN[next[0]] === CHAIN[id]) o *= 1 - E.inOut(prog(t, b1, b1 + .4));
  else if (next) { const q = E.inOut(prog(t, b1 - .1, b1 + .35)); o *= 1 - q; y -= 36 * q; bl += 10 * q; }
  return { o, y, bl };
}
// per frame: page visible while t in (b0 - .05, b1 + .6); inner layer gets beatIO; the PAGE gets the push-in scale,
// continuous along its chain, so a keep element and its counterpart on the next page line up exactly at the cut:
//   e.style.transform = `scale(${1 + .035 * prog(t, ...chainSpan(id))})`
// shared eyebrow of a chain: one copy outside the pages, full-frame container, same chain scale, in with the first page, out with the last.
// title swap inside a chain: old title out at b1 - b0 - .12 (outDur .3), new title in at lt .22.
```

## Morph recipes

- **Zoom from a detail to the whole (or back).** Interpolate zoom in log space: `z = exp(lerp(log zA, log zB, u))`;
  move the focus point linearly. For a "detail card becomes the full image" pull-back: clip to a window that lerps from
  the card rect to the full image's rect; draw the full image scaled by z about the detail's location and the detail at
  `ds*z` on top, fading the detail out as it shrinks (`prog(log z, log(z0*.7), log(z0*.1))`) and fading the full image
  in early with blur ∝ screen-px-per-source-pixel.
- **Hand-over.** Two copies of one object (old scene's, new scene's) must coincide in position, size and opacity at
  the cut: compute the start geometry of the new copy from the old copy's formula at the cut time, and hide the old copy
  from that frame (`if (t >= handover) hide`). Make the hosting scenes fully opaque at that moment (short env fades).
- **Fly into a HUD / onto the cover logo.** translate + scale toward the target centre with E.inOut; keep the flyer
  at full opacity until the target copy has faded in, then hide it.
- **Particles converge, logo bursts.** Ease-in (`c*c*c`) toward a point, shrink labels to their coloured dots with a
  short gradient trail (composite 'lighter'), a radial flash + expanding ring at the point, then reveal the logo with a
  radial mask `radial-gradient(circle,#000 r-28%,transparent r%)`, scale .7→1, brightness boost fading out.
- **Bars become bars.** One bar splits into n pieces (gap opening over .15 s), pieces move/resize to the new slots,
  heights morph to new values; colours map old→new categories; the new axis fades in while the old one fades out.
- **Push through a 3D grid.** Scale up a tilted grid of thumbnails ×2.6 with blur 10 px while it fades; the next
  scene's object appears from scale 2 + blur 16 → 1.

## Gotchas

- A `linearGradient` in objectBoundingBox units on a purely horizontal line/path has a zero-height box and renders
  nothing: use `gradientUnits="userSpaceOnUse"` or a solid colour (legend swatches!).
- Stroke draw-on (`getTotalLength` → dasharray/offset) with round linecaps shows a dot at length 0: keep opacity 0 until q > 0.
- `offsetLeft/Top` (summed up the offsetParent chain) give layout positions without transforms; use them for morph
  geometry, then apply the same page scale.
- Filters on large layers are fine for stills; avoid Math.random, Date, CSS animations/transitions: everything comes from t.
- Seam check after every timeline change: `compare -metric RMSE t00.00.png t<DUR-1/60>.png null:` ≈ 0.002 (grain only).
- Tracing data from a vector figure PDF: `pdftocairo -svg` for paths (apply `matrix(...)`), `pdftotext -bbox` for
  labels; markers are tiny filled paths whose fill colour identifies the series; recover values by per-axis linear
  interpolation from two printed tick values.

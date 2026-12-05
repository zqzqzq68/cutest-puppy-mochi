# Strategy — Draw the Cutest Puppy

## The idea

Mochi: a front-facing golden-cream puppy portrait, built to win on the
judge's first criterion — cuteness at first glance — before anything else.

- **Oversized glossy eyes** (the single biggest cuteness signal): large dark
  eyes with two white highlights each, soft lids and raised brows.
- **Floppy caramel ears** framing the round head, plus a little hair tuft,
  a red bow on one ear, pink blush and freckles.
- **Tongue out** and a small "w" mouth for a happy, mid-play expression.
- **A story in one frame:** a red collar with a gold heart tag, and a white
  daisy held between the front paws — a gift for the viewer. That is the
  originality beat: most entries are a head on a plain background; Mochi is
  a whole little scene (warm gradient, soft glow, hearts, paw prints,
  confetti dots, ground shadow, curling tail).
- **Craft:** a tight warm palette (cream / caramel / red / pink), symmetric
  composition centred on the face, and smooth anti-aliased edges.

## Implementation

`main.py` is a small software rasterizer plus a hand-rolled PNG encoder,
standard library only (`math`, `struct`, `zlib`):

- The scene is drawn at 2x supersampling (1600×1600) with scanline-filled
  ellipses (including rotated ones), polygons and stroked paths, then
  downsampled by 2×2 averaging for smooth edges.
- The PNG is encoded directly (IHDR / IDAT / IEND, zlib level 9, filter 0).
- Output: one file, `/output/entry.png`, 800×800, ~28 KB — far inside the
  gate (≤ 1 MiB, ≤ 1024×1024).
- Fully deterministic: no randomness, no clock, no network, no input files.
  Runs in under a second.

## Verification

- `python3 main.py` writes `/output/entry.png`; inspected visually — the
  puppy reads clearly at a glance (eyes, ears, bow, tongue, daisy).
- `node cli/makefun.mjs check` on the repository (see the kit in the
  build directory).

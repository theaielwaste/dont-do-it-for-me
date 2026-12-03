#!/usr/bin/env python3
"""Build clean ddifm SVG lockups, icon, and raster assets.

Redraws the A+C concept (prompt chevron + block cursor, plus 'ddifm' wordmark)
as hand-written SVG with Inter ExtraBold glyphs converted to outlines.
No external font dependencies in the output files.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import OverlapMode, instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.misc.transform import Transform

OUT = os.path.dirname(os.path.abspath(__file__))
INTER = (
    "/usr/share/fonts/truetype/sand-box/google/Inter/"
    "Inter-VariableFont_opsz,wght.ttf"
)

RUST = "#9c2e1c"
PAPER = "#f6f1e8"

# Icon is designed on a 280×280 canvas (stroke inset, so the mark fills the box).
ICON = 280
STROKE = 16
OUTER_R = 32
# Chevron: exact 45° arms, square caps, mitered tip. Numbers from the concept,
# squared and cleaned (the source JPEG was slightly non-square).
# Perp thickness T = 13.5 * sqrt(2) ≈ 19.09; horizontal thickness 27.
CHEVRON = {
    "top": (70.5, 75.5),
    "tip": (135.0, 140.0),
    "bottom": (70.5, 204.5),
    "lower_left": (57.0, 191.0),
    "crotch": (108.0, 140.0),
    "upper_left": (57.0, 89.0),
}
CURSOR = {"x": 151.0, "y": 86.0, "w": 72.0, "h": 108.0}


def round_path(d: str, nd: int = 2) -> str:
    def repl(m: re.Match) -> str:
        v = float(m.group(0))
        r = round(v, nd)
        if abs(r - round(r)) < 10 ** (-nd):
            return str(int(round(r)))
        s = f"{r:.{nd}f}".rstrip("0").rstrip(".")
        return s

    return re.sub(r"-?\d+\.?\d*(?:[eE][-+]?\d+)?", repl, d)


def instantiate(weight: float, opsz: float = 32) -> TTFont:
    font = TTFont(INTER)
    return instantiateVariableFont(
        font, {"wght": weight, "opsz": opsz}, overlap=OverlapMode.REMOVE
    )


class FontOutlines:
    def __init__(self, inst: TTFont):
        self.inst = inst
        self.gs = inst.getGlyphSet()
        self.cmap = inst.getBestCmap()
        self.upem = inst["head"].unitsPerEm

    def glyph(self, ch: str):
        name = self.cmap[ord(ch)]
        return name, self.gs[name]

    def bounds(self, ch: str):
        name, g = self.glyph(ch)
        bp = BoundsPen(self.gs)
        g.draw(bp)
        return bp.bounds, g.width

    def path(self, ch: str, scale: float, ox: float, baseline: float) -> str:
        _, g = self.glyph(ch)
        # Font y-up → SVG y-down; origin at baseline, then shift by ox.
        t = Transform(scale, 0, 0, -scale, ox, baseline)
        svg_pen = SVGPathPen(self.gs)
        g.draw(TransformPen(svg_pen, t))
        return round_path(svg_pen.getCommands(), 2)

    def text_paths(
        self,
        text: str,
        scale: float,
        ox: float,
        baseline: float,
        tracking: float = 0.0,
    ) -> tuple[list[str], float, tuple[float, float, float, float]]:
        """Return (paths, end_x, ink_bounds xmin,ymin,xmax,ymax). tracking is in font units, added after each glyph (except last)."""
        paths = []
        x = ox
        ink = None
        for i, ch in enumerate(text):
            _, g = self.glyph(ch)
            bp = BoundsPen(self.gs)
            g.draw(bp)
            b = bp.bounds
            if b is not None:
                paths.append(self.path(ch, scale, x, baseline))
                gb = (
                    x + b[0] * scale,
                    baseline - b[3] * scale,
                    x + b[2] * scale,
                    baseline - b[1] * scale,
                )
                if ink is None:
                    ink = list(gb)
                else:
                    ink[0] = min(ink[0], gb[0])
                    ink[1] = min(ink[1], gb[1])
                    ink[2] = max(ink[2], gb[2])
                    ink[3] = max(ink[3], gb[3])
            x += g.width * scale
            if i < len(text) - 1:
                x += tracking * scale
        if ink is None:
            ink = [ox, baseline, x, baseline]
        return paths, x, tuple(ink)


def icon_paths(ox: float = 0.0, oy: float = 0.0, size: float = ICON) -> str:
    """Filled rust paths for the mark, scaled to size and translated to (ox, oy)."""
    s = size / ICON

    def X(x: float) -> float:
        return round(ox + x * s, 3)

    def Y(y: float) -> float:
        return round(oy + y * s, 3)

    def N(v: float) -> float:
        return round(v * s, 3)

    # Frame: evenodd rounded-rect ring.
    # Outer 0,0 280,280 r=32; inner 16,16 248,248 r=16.
    outer_r = N(OUTER_R)
    inner_r = N(OUTER_R - STROKE)
    inset = N(STROKE)
    outer = N(ICON)
    inner_box = N(ICON - 2 * STROKE)

    def rounded_rect(x, y, w, h, r) -> str:
        # Clockwise, starting at top edge after the left corner.
        return (
            f"M{x+r},{y} H{x+w-r} "
            f"A{r},{r} 0 0 1 {x+w},{y+r} "
            f"V{y+h-r} "
            f"A{r},{r} 0 0 1 {x+w-r},{y+h} "
            f"H{x+r} "
            f"A{r},{r} 0 0 1 {x},{y+h-r} "
            f"V{y+r} "
            f"A{r},{r} 0 0 1 {x+r},{y} Z"
        )

    frame = (
        rounded_rect(X(0), Y(0), outer, outer, outer_r)
        + " "
        + rounded_rect(X(STROKE), Y(STROKE), inner_box, inner_box, inner_r)
    )

    c = CHEVRON
    chev = (
        f"M{X(c['top'][0])},{Y(c['top'][1])} "
        f"L{X(c['tip'][0])},{Y(c['tip'][1])} "
        f"L{X(c['bottom'][0])},{Y(c['bottom'][1])} "
        f"L{X(c['lower_left'][0])},{Y(c['lower_left'][1])} "
        f"L{X(c['crotch'][0])},{Y(c['crotch'][1])} "
        f"L{X(c['upper_left'][0])},{Y(c['upper_left'][1])} Z"
    )
    cur = CURSOR
    cursor = (
        f"M{X(cur['x'])},{Y(cur['y'])} "
        f"h{N(cur['w'])} v{N(cur['h'])} h{-N(cur['w'])} Z"
    )
    return frame, chev, cursor


def icon_group(ox=0.0, oy=0.0, size=ICON, fill=RUST) -> str:
    frame, chev, cursor = icon_paths(ox, oy, size)
    return (
        f'  <g fill="{fill}">\n'
        f'    <path fill-rule="evenodd" d="{frame}"/>\n'
        f'    <path d="{chev}"/>\n'
        f'    <path d="{cursor}"/>\n'
        f"  </g>\n"
    )


def svg_wrap(viewbox: str, body: str, title: str, paper: bool = False, width=None, height=None) -> str:
    def fmt(n: float) -> str:
        r = round(float(n), 2)
        return str(int(r)) if r == int(r) else f"{r:.2f}".rstrip("0").rstrip(".")

    parts = [fmt(x) for x in viewbox.split()]
    viewbox = " ".join(parts)
    vb = [float(x) for x in parts]
    size_attrs = ""
    if width and height:
        size_attrs = f' width="{width}" height="{height}"'
    bg = ""
    if paper:
        bg = f'  <rect x="{parts[0]}" y="{parts[1]}" width="{parts[2]}" height="{parts[3]}" fill="{PAPER}"/>\n'
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}"{size_attrs} '
        f'role="img" aria-label="{title}">\n'
        f"  <title>{title}</title>\n"
        f"{bg}{body}</svg>\n"
    )


def write(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", path, "bytes", len(text))


def rsvg(src: str, dest: str, width: int | None = None, height: int | None = None, background: str | None = None) -> None:
    cmd = ["rsvg-convert", src, "-o", dest]
    if width:
        cmd[1:1] = ["-w", str(width)]
    if height:
        cmd.extend(["-h", str(height)])
        if width:
            # force exact box; default keeps aspect
            pass
    if width and height:
        cmd.extend(["--keep-aspect-ratio"])  # actually we want exact canvas for banners
    if background:
        cmd.extend(["-b", background])
    # Rebuild more carefully
    cmd = ["rsvg-convert"]
    if width:
        cmd += ["-w", str(width)]
    if height:
        cmd += ["-h", str(height)]
    if width and height:
        # For exact pixel canvases (social, banner) the SVG viewBox already
        # matches the target aspect, so -w and -h together is fine.
        pass
    if background:
        cmd += ["-b", background]
    cmd += [src, "-o", dest]
    subprocess.check_call(cmd)
    print("raster", dest)


def build():
    extra = FontOutlines(instantiate(800, 32))
    regular = FontOutlines(instantiate(500, 18))  # Medium for tagline

    # --- Icon SVG (square, transparent) ---
    # Hair of padding so the stroke isn't clipped when rasterized on the edge.
    pad = 4
    icon_svg = svg_wrap(
        f"{-pad} {-pad} {ICON + 2 * pad} {ICON + 2 * pad}",
        icon_group(0, 0, ICON),
        "ddifm icon",
        paper=False,
    )
    write(os.path.join(OUT, "ddifm-icon.svg"), icon_svg)

    # --- Wordmark layout ---
    # Icon is 280. Concept had letter ink height ≈ 0.585 of the icon (169/289).
    # Use the 'd' typographic cap (y=1490, plus 23 overshoot) to size it.
    d_bounds, d_adv = extra.bounds("d")
    d_ink_h = d_bounds[3] - d_bounds[1]  # 1513-ish
    letter_h = ICON * (169 / 289)  # 163.74, match concept proportions
    scale = letter_h / d_ink_h

    # Gap between icon and wordmark: concept 55/278 of icon ≈ 55.4
    gap = ICON * (55 / 278)

    # Block cursor after the word: concept 50×73 on a 169-tall letter,
    # gap after 'm' of 22.
    block_w = letter_h * (50 / 169)
    block_h = letter_h * (73 / 169)
    block_gap = letter_h * (22 / 169)

    # Natural tracking; slightly tight to match the concept's compact set.
    # Experimented values are in em-units (UPEM=2048). Start at 0, tweak after preview.
    tracking = -20  # very slight tighten

    # Temporary layout at origin to measure, then place.
    tmp_paths, tmp_end, tmp_ink = extra.text_paths("ddifm", scale, 0, 0, tracking=tracking)
    # ink: xmin, ymin, xmax, ymax relative to baseline 0 (ymin is top, since y-down after transform)
    # At baseline 0: ymin is negative (tops above baseline).
    ink_top = tmp_ink[1]  # negative
    ink_bot = tmp_ink[3]  # d overshoot below baseline, positive
    ink_h = ink_bot - ink_top
    # Vertically center the wordmark ink with the icon (center at ICON/2).
    baseline = (ICON / 2) - (ink_top + ink_bot) / 2
    word_x = ICON + gap - tmp_ink[0]  # align so left ink sits 'gap' after the icon
    # Recompute with final origin
    wm_paths, wm_end, wm_ink = extra.text_paths(
        "ddifm", scale, word_x, baseline, tracking=tracking
    )
    block_x = wm_end + block_gap
    # Sit the block on the typographic baseline (concept: same as the bottom of the letters,
    # ignoring the slight d overshoot). Bottom = baseline, top = baseline - block_h.
    # Optical: align the block bottom with the flat baseline, not the overshoot.
    block_y = baseline - block_h
    block_path = (
        f"M{round(block_x,2)},{round(block_y,2)} "
        f"h{round(block_w,2)} v{round(block_h,2)} h{-round(block_w,2)} Z"
    )
    lockup_right = block_x + block_w
    lockup_w = lockup_right  # from 0
    lockup_h = ICON

    print(
        f"scale={scale:.5f} letter_h={letter_h:.2f} gap={gap:.2f} "
        f"baseline={baseline:.2f} word_ink={tuple(round(x,2) for x in wm_ink)} "
        f"block=({block_x:.2f},{block_y:.2f},{block_w:.2f},{block_h:.2f}) "
        f"lockup={lockup_w:.2f}x{lockup_h:.2f}"
    )

    wordmark_paths_svg = "\n".join(
        f'    <path d="{p}"/>' for p in wm_paths
    )
    wordmark_group = (
        f'  <g fill="{RUST}">\n'
        f"{wordmark_paths_svg}\n"
        f'    <path d="{block_path}"/>\n'
        f"  </g>\n"
    )

    # Padding around the lockup for the standalone files.
    lpad = 32
    # viewBox from (-lpad, -lpad) to (lockup_w+lpad, ICON+lpad)
    vb = f"{-lpad:.2f} {-lpad:.2f} {lockup_w + 2 * lpad:.2f} {ICON + 2 * lpad:.2f}"
    lockup_body = icon_group(0, 0, ICON) + wordmark_group
    write(
        os.path.join(OUT, "ddifm-lockup.svg"),
        svg_wrap(vb, lockup_body, "ddifm — dont-do-it-for-me", paper=False),
    )
    write(
        os.path.join(OUT, "ddifm-lockup-paper.svg"),
        svg_wrap(vb, lockup_body, "ddifm — dont-do-it-for-me", paper=True),
    )

    # --- Social 1280×640 ---
    # Center the lockup, tagline below. Scale the lockup to a comfortable width.
    SW, SH = 1280, 640
    # Leave side margins ~12% and room for the tagline under the mark.
    target_lockup_w = SW * 0.72  # ~922
    ls = target_lockup_w / lockup_w
    scaled_h = ICON * ls
    scaled_w = lockup_w * ls
    # Tagline
    tagline = "a Neovim + git tutor that teaches instead of doing it for you"
    # Gap between lockup and tagline, then tagline height, then vertical packing.
    tag_gap = 56
    # Font size for tagline: around 28–34px at this canvas.
    tag_px = 30
    tag_scale = tag_px / regular.upem
    # We'll draw the tagline as one line if it fits with margins, else two.
    # Measure one-line width at this size with a bit of loose tracking.
    tag_track = 20  # slight open tracking for a small sentence
    _, tag_end, tag_ink = regular.text_paths(tagline, tag_scale, 0, 0, tracking=tag_track)
    tag_w = tag_ink[2] - tag_ink[0]
    side_margin = 80
    print(f"tagline one-line width at {tag_px}px: {tag_w:.1f} (canvas {SW}, margins {side_margin})")

    # Vertical stack: lockup + gap + tagline, centered as a group, slightly above true center
    # so it doesn't feel bottom-heavy.
    tag_ink_h = tag_ink[3] - tag_ink[1]
    stack_h = scaled_h + tag_gap + tag_ink_h
    top = (SH - stack_h) / 2 - 8  # slight optical lift
    lockup_ox = (SW - scaled_w) / 2
    lockup_oy = top
    # Tagline baseline: after the lockup + gap, plus the offset from ink top.
    # If the lockup is drawn with a scale `ls` at (lockup_ox, lockup_oy),
    # its local (0,0)-(lockup_w,ICON) maps to that.
    tag_baseline = lockup_oy + scaled_h + tag_gap + (-tag_ink[1])
    tag_ox = (SW - tag_w) / 2 - tag_ink[0]
    tag_paths, _, _ = regular.text_paths(
        tagline, tag_scale, tag_ox, tag_baseline, tracking=tag_track
    )
    tag_svg = "\n".join(f'    <path d="{p}"/>' for p in tag_paths)

    # Scale lockup via a group transform
    social_body = (
        f'  <g transform="translate({lockup_ox:.2f},{lockup_oy:.2f}) scale({ls:.6f})">\n'
        + icon_group(0, 0, ICON)
        + wordmark_group
        + "  </g>\n"
        + f'  <g fill="{RUST}">\n{tag_svg}\n  </g>\n'
    )
    write(
        os.path.join(OUT, "ddifm-social.svg"),
        svg_wrap(f"0 0 {SW} {SH}", social_body, "ddifm — dont-do-it-for-me", paper=True, width=SW, height=SH),
    )

    # --- X banner 1500×500 ---
    BW, BH = 1500, 500
    # Wider, shorter: lockup centered, no tagline. Use a large but not cramped size.
    target_w = BW * 0.70
    # Also cap height to leave vertical breathing room (~42% of banner height).
    max_h = BH * 0.50
    bs = min(target_w / lockup_w, max_h / ICON)
    bw = lockup_w * bs
    bh = ICON * bs
    bx = (BW - bw) / 2
    by = (BH - bh) / 2
    banner_body = (
        f'  <g transform="translate({bx:.2f},{by:.2f}) scale({bs:.6f})">\n'
        + icon_group(0, 0, ICON)
        + wordmark_group
        + "  </g>\n"
    )
    write(
        os.path.join(OUT, "ddifm-x-banner.svg"),
        svg_wrap(f"0 0 {BW} {BH}", banner_body, "ddifm — dont-do-it-for-me", paper=True, width=BW, height=BH),
    )

    # --- Rasterize ---
    rsvg(os.path.join(OUT, "ddifm-icon.svg"), os.path.join(OUT, "ddifm-icon-512.png"), width=512, height=512)
    rsvg(os.path.join(OUT, "ddifm-icon.svg"), os.path.join(OUT, "ddifm-icon-192.png"), width=192, height=192)
    rsvg(os.path.join(OUT, "ddifm-icon.svg"), os.path.join(OUT, "favicon-32.png"), width=32, height=32, background=PAPER)
    # Lockup ~1200 wide (use the paper one for a finished preview, and also a transparent?)
    # Task: ddifm-lockup.png (~1200 wide) — render the transparent lockup, with
    # a paper background so the PNG is usable as a shareable image.
    # Compute height from aspect.
    vb_nums = [float(x) for x in vb.split()]
    aspect = vb_nums[3] / vb_nums[2]
    lockup_png_w = 1200
    lockup_png_h = round(lockup_png_w * aspect)
    rsvg(
        os.path.join(OUT, "ddifm-lockup-paper.svg"),
        os.path.join(OUT, "ddifm-lockup.png"),
        width=lockup_png_w,
        height=lockup_png_h,
    )
    rsvg(os.path.join(OUT, "ddifm-social.svg"), os.path.join(OUT, "ddifm-social.png"), width=SW, height=SH)
    rsvg(os.path.join(OUT, "ddifm-x-banner.svg"), os.path.join(OUT, "ddifm-x-banner.png"), width=BW, height=BH)

    # Also a few inspection sizes
    rsvg(os.path.join(OUT, "ddifm-icon.svg"), os.path.join(OUT, "_preview-icon-280.png"), width=280, height=280)
    rsvg(os.path.join(OUT, "ddifm-lockup-paper.svg"), os.path.join(OUT, "_preview-lockup.png"), width=1600)
    # Favicon zoomed for inspection (nearest later via PIL if needed)
    print("done build")


if __name__ == "__main__":
    build()

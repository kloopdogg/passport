"""Passport card PNG generation (Pillow).

Renders a print-friendly, light-mode "passport data page": parchment paper, an
embossed tier seal, holder data fields, a panel of collected visa stamps (with
their real aspect ratios preserved), and a machine-readable-zone footer.

Fonts are bundled (Fraunces + JetBrains Mono, both OFL) so the card looks
identical on local macOS dev and the Linux App Service in production.
"""

import io
import math
import random
import uuid as _uuid_mod
from datetime import date
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

# ---------------------------------------------------------------- dimensions
CARD_W = 1100
CARD_H = 700
MARGIN = 22

# Stamp panel (collected visas). The stamp *centers* are laid out inside this
# rectangle; used by both stamp_positions() and the renderer.
PANEL_X0, PANEL_Y0 = 50, 392
PANEL_X1, PANEL_Y1 = 1050, 600
STAMP_BOX = 118
SLOT_W = 150
SLOT_H = 150

PROGRAM_NAME = "PASSPORT"
PROGRAM_SUB = "ARCHITECT GROWTH PROGRAM"

# ----------------------------------------------------------------- palette
PAPER = (243, 234, 214)
PAPER_HI = (250, 244, 230)
PAPER_LO = (231, 219, 194)
RULE_FAINT = (223, 210, 182)
INK = (58, 44, 26)
INK_SOFT = (93, 77, 54)
INK_FAINT = (140, 122, 92)
LEATHER = (138, 90, 43)
BRASS = (176, 134, 49)
SEAL_RING = (255, 252, 244)

# Per-tier ink colors — mirrors the UI's light-mode --tier-N tokens.
TIER_COLORS: dict[int, tuple[int, int, int]] = {
    1: (138, 129, 112),
    2: (160, 106, 54),
    3: (63, 125, 87),
    4: (47, 116, 136),
    5: (122, 74, 142),
    6: (192, 138, 38),
}

FONT_DIR = Path(__file__).parent / "assets" / "fonts"
_FRAUNCES = FONT_DIR / "Fraunces.ttf"
_JBMONO = FONT_DIR / "JetBrainsMono.ttf"


def _seed(architect_id: str) -> int:
    return _uuid_mod.UUID(str(architect_id)).int % (2**31)


def stamp_positions(architect_id: str, count: int) -> list[tuple[int, int, float]]:
    """Return stable (center_x, center_y, rotation_deg) for each stamp slot.

    Seeded by architect ID so the scatter is identical across downloads.
    """
    rng = random.Random(_seed(architect_id))
    avail_w = PANEL_X1 - PANEL_X0
    cols = max(1, avail_w // SLOT_W)
    result: list[tuple[int, int, float]] = []
    for i in range(count):
        col = i % cols
        row = i // cols
        base_x = PANEL_X0 + SLOT_W // 2 + col * SLOT_W
        base_y = PANEL_Y0 + SLOT_H // 2 + row * SLOT_H
        x_off = rng.randint(-14, 14)
        y_off = rng.randint(-8, 8)
        rotation = rng.uniform(-13.0, 13.0)
        result.append((base_x + x_off, base_y + y_off, rotation))
    return result


# --------------------------------------------------------------- font cache
@lru_cache(maxsize=64)
def _serif(size: int, weight: int = 600, opsz: int | None = None) -> ImageFont.FreeTypeFont:
    o = opsz if opsz is not None else max(9, min(144, size))
    try:
        f = ImageFont.truetype(str(_FRAUNCES), size)
        f.set_variation_by_axes([o, weight, 0, 0])  # [opsz, weight, soft, wonky]
        return f
    except Exception:
        return ImageFont.load_default(size=size)


@lru_cache(maxsize=32)
def _mono(size: int, weight: int = 500) -> ImageFont.FreeTypeFont:
    try:
        f = ImageFont.truetype(str(_JBMONO), size)
        f.set_variation_by_axes([weight])
        return f
    except Exception:
        return ImageFont.load_default(size=size)


# --------------------------------------------------------------- primitives
def _tracked(draw, x, y, text, font, fill, tracking=0.0) -> float:
    """Draw left-aligned text with letter spacing; returns the end x."""
    cx = float(x)
    for ch in text:
        draw.text((cx, y), ch, font=font, fill=fill)
        cx += font.getlength(ch) + tracking
    return cx - tracking


def _tracked_width(text, font, tracking=0.0) -> float:
    return sum(font.getlength(ch) + tracking for ch in text) - tracking if text else 0.0


def _paper(card_h: int = CARD_H) -> Image.Image:
    """Parchment base with a gentle vertical gradient, vignette, and flecks."""
    # vertical gradient: build one column, then stretch (fast, no per-pixel loop)
    grad = Image.new("RGB", (1, card_h))
    gp = grad.load()
    for y in range(card_h):
        t = y / card_h
        gp[0, y] = (
            int(PAPER_HI[0] + (PAPER_LO[0] - PAPER_HI[0]) * t),
            int(PAPER_HI[1] + (PAPER_LO[1] - PAPER_HI[1]) * t),
            int(PAPER_HI[2] + (PAPER_LO[2] - PAPER_HI[2]) * t),
        )
    card = grad.resize((CARD_W, card_h)).convert("RGBA")

    # corner vignette
    vig = Image.new("L", (CARD_W, card_h), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-260, -200, CARD_W + 260, card_h + 200], fill=255)
    vig = ImageOps.invert(vig).filter(ImageFilter.GaussianBlur(120))
    shade = Image.new("RGBA", (CARD_W, card_h), (120, 86, 40, 0))
    shade.putalpha(vig.point(lambda v: int(v * 0.28)))
    card = Image.alpha_composite(card, shade)

    # faint paper flecks (seeded so the texture is stable, not jittery).
    # Use opaque, slightly-darker-paper specks — a low-alpha fill would punch
    # transparent holes here (ImageDraw replaces alpha on RGBA, not blends).
    rng = random.Random(7)
    fleck = ImageDraw.Draw(card)
    for _ in range(240):
        fx, fy = rng.randint(0, CARD_W), rng.randint(0, card_h)
        tone = rng.randint(16, 30)
        fleck.ellipse(
            [fx, fy, fx + 1, fy + 1],
            fill=(PAPER[0] - tone, PAPER[1] - tone, PAPER[2] - tone, 255),
        )

    # Clip the parchment to the card "page" so everything outside the frame is
    # transparent (prints clean on white; sits cleanly on any background).
    base = Image.new("RGBA", (CARD_W, card_h), (0, 0, 0, 0))
    page = MARGIN - 2
    mask = Image.new("L", (CARD_W, card_h), 0)
    ImageDraw.Draw(mask).rectangle([page, page, CARD_W - page, card_h - page], fill=255)
    base.paste(card, (0, 0), mask)
    return base


def _draw_frame(draw, card_h: int = CARD_H) -> None:
    draw.rectangle([MARGIN, MARGIN, CARD_W - MARGIN, card_h - MARGIN], outline=LEATHER, width=3)
    inset = MARGIN + 8
    draw.rectangle([inset, inset, CARD_W - inset, card_h - inset], outline=BRASS, width=1)
    # corner diamonds
    for cx, cy in [
        (inset, inset),
        (CARD_W - inset, inset),
        (inset, CARD_H - inset),
        (CARD_W - inset, CARD_H - inset),
    ]:
        d = 7
        draw.polygon([(cx, cy - d), (cx + d, cy), (cx, cy + d), (cx - d, cy)], fill=BRASS)


def _double_rule(draw, x0, x1, y) -> None:
    draw.line([(x0, y), (x1, y)], fill=LEATHER, width=2)
    draw.line([(x0, y + 4), (x1, y + 4)], fill=BRASS, width=1)


def _draw_seal(card, cx, cy, r, number, color) -> None:
    """Embossed tier crest: filled disc, dashed laurel ring, tier number."""
    layer = Image.new("RGBA", (r * 2 + 24, r * 2 + 24), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    lc = (r + 12, r + 12)

    # drop shadow
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([lc[0] - r, lc[1] - r + 4, lc[0] + r, lc[1] + r + 4], fill=(40, 28, 12, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    layer = Image.alpha_composite(layer, sh)
    ld = ImageDraw.Draw(layer)

    # base disc + outer ring
    ld.ellipse([lc[0] - r, lc[1] - r, lc[0] + r, lc[1] + r], fill=(*color, 255))
    ld.ellipse([lc[0] - r, lc[1] - r, lc[0] + r, lc[1] + r], outline=INK, width=2)

    # emboss: light top-left highlight, dark bottom-right
    ld.arc([lc[0] - r + 3, lc[1] - r + 3, lc[0] + r - 3, lc[1] + r - 3], 135, 315,
           fill=(255, 255, 255, 90), width=3)
    ld.arc([lc[0] - r + 3, lc[1] - r + 3, lc[0] + r - 3, lc[1] + r - 3], 315, 495,
           fill=(0, 0, 0, 60), width=3)

    # dashed laurel ring
    import math
    rr = r - 13
    for deg in range(0, 360, 11):
        a = math.radians(deg)
        dx, dy = lc[0] + rr * math.cos(a), lc[1] + rr * math.sin(a)
        ld.ellipse([dx - 1.6, dy - 1.6, dx + 1.6, dy + 1.6], fill=SEAL_RING)

    # tier number
    nf = _serif(int(r * 1.05), weight=600, opsz=72)
    ld.text(lc, str(number), font=nf, fill=SEAL_RING, anchor="mm")

    card.alpha_composite(layer, (cx - lc[0], cy - lc[1]))


def _field(draw, x, y, label, value, value_size=30, value_weight=600) -> None:
    _tracked(draw, x, y, label.upper(), _mono(13, 600), INK_FAINT, tracking=2.2)
    draw.text((x, y + 20), value, font=_serif(value_size, weight=value_weight, opsz=value_size), fill=INK)


def _star_points(cx, cy, r_out, r_in, n=5):
    import math
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _placeholder(box: int) -> Image.Image:
    """An unfilled stamp slot — dashed ring with a faint star."""
    import math
    img = Image.new("RGBA", (box, box), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = box / 2
    r = box / 2 - 4
    for deg in range(0, 360, 14):
        a = math.radians(deg)
        dx, dy = c + r * math.cos(a), c + r * math.sin(a)
        d.ellipse([dx - 2, dy - 2, dx + 2, dy + 2], fill=(*INK_FAINT, 150))
    d.polygon(_star_points(c, c, box * 0.17, box * 0.07), fill=(*INK_FAINT, 150))
    return img


def _paste_stamp(card, img_bytes, cx, cy, rotation) -> None:
    if img_bytes is None:
        stamp = _placeholder(STAMP_BOX)
    else:
        try:
            src = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
            # preserve aspect ratio — fit within the box (this fixes the skew)
            stamp = ImageOps.contain(src, (STAMP_BOX, STAMP_BOX), Image.LANCZOS)
        except Exception:
            stamp = _placeholder(STAMP_BOX)

    rot = stamp.rotate(rotation, expand=True, resample=Image.BICUBIC)

    ox, oy = cx - rot.width // 2, cy - rot.height // 2
    card.alpha_composite(rot, (ox, oy))


def _mrz(name: str, tier_name: str, doc_id: str) -> tuple[str, str]:
    """Fabricate a passport-style machine-readable zone (decorative)."""
    parts = [p for p in name.upper().split() if p.isalpha() or p.isalnum()]
    surname = parts[-1] if parts else "ARCHITECT"
    given = "<".join(parts[:-1]) if len(parts) > 1 else "TRAVELER"
    line1 = f"P<ARC{surname}<<{given}"
    line1 = (line1 + "<" * 44)[:44]
    docnum = doc_id.replace("-", "").upper()[:9].ljust(9, "<")
    tier_code = "".join(c for c in tier_name.upper() if c.isalpha())[:3].ljust(3, "<")
    line2 = f"{docnum}<ARC{tier_code}<<<<<<<<<<<<<<<<<<<<"
    line2 = (line2 + "<" * 44)[:44]
    return line1, line2


def generate_card(
    architect_name: str,
    tier: dict,
    architect_id: str,
    stamp_images: list[bytes | None],
    work_location: str | None = None,
) -> bytes:
    """Render a passport card PNG and return raw bytes."""
    tier_number = int(tier.get("tier", 1))
    tier_name = str(tier.get("name", "Newcomer"))
    color = TIER_COLORS.get(tier_number, TIER_COLORS[1])
    count = len(stamp_images)
    location_code = work_location or "IN-O"

    # Dynamic card height: panel grows to fit all stamp rows; MRZ shifts down.
    cols = max(1, (PANEL_X1 - PANEL_X0) // SLOT_W)
    num_rows = max(1, math.ceil(count / cols)) if count > 0 else 1
    panel_bottom = PANEL_Y0 + num_rows * SLOT_H + 20
    mrz_top = panel_bottom + 6
    mrz_bottom = mrz_top + 54
    card_h = max(CARD_H, mrz_bottom + MARGIN + 10)

    card = _paper(card_h)
    draw = ImageDraw.Draw(card)
    _draw_frame(draw, card_h)

    left = MARGIN + 28  # 50

    # ---- header
    _tracked(draw, left + 2, 44, PROGRAM_SUB, _mono(14, 600), INK_FAINT, tracking=3.0)
    draw.text((left, 58), PROGRAM_NAME, font=_serif(78, weight=600, opsz=144), fill=INK)

    # header meta, right-aligned
    right = CARD_W - left
    meta_label = "TYPE        CODE        PASSPORT Nº"
    meta_val = f"{location_code:<4}       ARC         {str(architect_id).replace('-', '')[:8].upper()}"
    lw = _tracked_width(meta_label, _mono(13, 600), 1.0)
    _tracked(draw, right - lw, 58, meta_label, _mono(13, 600), INK_FAINT, tracking=1.0)
    vw = _tracked_width(meta_val, _mono(15, 600), 1.0)
    _tracked(draw, right - vw, 80, meta_val, _mono(15, 600), INK_SOFT, tracking=1.0)

    _double_rule(draw, left, right, 150)

    # ---- holder data section
    # seal centered vertically between the two rules at y=150 and y=348
    _draw_seal(card, cx=left + 86, cy=249, r=74, number=tier_number, color=color)
    fx = left + 210
    _field(draw, fx, 188, "Holder", architect_name, value_size=38)
    _field(draw, fx, 256, "Explorer Tier", f"{tier_name} · {tier_number}", value_size=27)
    _field(draw, fx + 360, 256, "Stamps", str(count), value_size=27)
    _field(draw, fx + 540, 256, "Date of Issue", date.today().strftime("%d %b %Y").upper(),
           value_size=24)

    _double_rule(draw, left, right, 348)

    # ---- visas & stamps panel
    _tracked(draw, left + 2, 364, "VISAS & STAMPS COLLECTED", _mono(14, 600), INK_FAINT, tracking=3.0)
    panel = [left, 388, right, panel_bottom]
    draw.rounded_rectangle(panel, radius=10, fill=(*PAPER_HI, 255), outline=RULE_FAINT, width=1)
    for ly in range(panel[1] + 38, panel[3], 40):  # ledger rules
        draw.line([(panel[0] + 14, ly), (panel[2] - 14, ly)], fill=RULE_FAINT, width=1)

    if count == 0:
        ef = _serif(22, weight=500, opsz=24)
        draw.text(((left + right) / 2, (panel[1] + panel[3]) / 2),
                  "No stamps yet — your journey is just beginning.",
                  font=ef, fill=INK_FAINT, anchor="mm")
    else:
        for img_bytes, (cx, cy, rot) in zip(stamp_images, stamp_positions(architect_id, count)):
            _paste_stamp(card, img_bytes, cx, cy, rot)

    # ---- MRZ footer
    draw.rounded_rectangle([left, mrz_top, right, mrz_bottom], radius=6, fill=(*PAPER_LO, 255))
    l1, l2 = _mrz(architect_name, tier_name, str(architect_id))
    _tracked(draw, left + 16, mrz_top + 6, l1, _mono(17, 500), INK_SOFT, tracking=1.6)
    _tracked(draw, left + 16, mrz_top + 28, l2, _mono(17, 500), INK_SOFT, tracking=1.6)

    buf = io.BytesIO()
    card.save(buf, format="PNG")
    return buf.getvalue()

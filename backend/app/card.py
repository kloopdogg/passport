import io
import random
import uuid as _uuid_mod

from PIL import Image, ImageDraw, ImageFont

CARD_W = 820
CARD_H = 520
CARD_BG = (255, 250, 230)
HEADER_H = 90
HEADER_COLOR = (20, 60, 120)
STAMP_SIZE = 80
SLOT_W = STAMP_SIZE + 30
SLOT_H = STAMP_SIZE + 30
STAMP_AREA_TOP = HEADER_H + 10
PROGRAM_NAME = "Passport Program"


def _seed(architect_id: str) -> int:
    return _uuid_mod.UUID(str(architect_id)).int % (2**31)


def stamp_positions(architect_id: str, count: int) -> list[tuple[int, int, float]]:
    """Return stable (center_x, center_y, rotation_deg) for each stamp slot."""
    rng = random.Random(_seed(architect_id))
    cols = max(1, CARD_W // SLOT_W)
    result = []
    for i in range(count):
        col = i % cols
        row = i // cols
        base_x = SLOT_W // 2 + col * SLOT_W
        base_y = STAMP_AREA_TOP + SLOT_H // 2 + row * SLOT_H
        x_offset = rng.randint(-12, 12)
        rotation = rng.uniform(-15.0, 15.0)
        result.append((base_x + x_offset, base_y, rotation))
    return result


def _font(size: int) -> ImageFont.ImageFont:
    return ImageFont.load_default(size=size)


def generate_card(
    architect_name: str,
    tier_name: str,
    architect_id: str,
    stamp_images: list[bytes | None],
) -> bytes:
    """Render a passport card PNG and return raw bytes."""
    card = Image.new("RGB", (CARD_W, CARD_H), CARD_BG)
    draw = ImageDraw.Draw(card)

    # Header bar
    draw.rectangle([0, 0, CARD_W, HEADER_H], fill=HEADER_COLOR)
    draw.text((20, 12), PROGRAM_NAME, fill=(255, 255, 255), font=_font(28))
    draw.text((20, 52), f"{architect_name}  ·  {tier_name}", fill=(180, 210, 255), font=_font(18))

    positions = stamp_positions(architect_id, len(stamp_images))
    for img_bytes, (cx, cy, rotation) in zip(stamp_images, positions):
        if img_bytes is None:
            stamp = Image.new("RGBA", (STAMP_SIZE, STAMP_SIZE), (180, 180, 180, 200))
        else:
            stamp = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
            stamp = stamp.resize((STAMP_SIZE, STAMP_SIZE), Image.LANCZOS)

        rotated = stamp.rotate(rotation, expand=True, resample=Image.BICUBIC)
        px = cx - rotated.width // 2
        py = cy - rotated.height // 2
        card.paste(rotated, (px, py), rotated)

    buf = io.BytesIO()
    card.save(buf, format="PNG")
    return buf.getvalue()

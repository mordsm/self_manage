from __future__ import annotations

from pathlib import Path

from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont, ImageOps

CANVAS_SIZE = (1920, 1080)
FONT_PATH = Path(r"C:\Windows\Fonts\arial.ttf")
PANEL_WIDTH = 660
PANEL_PADDING_X = 120
TITLE_TOP = 54
BODY_TOP = 150
BODY_BOTTOM = 1020


def _visual_line(text: str) -> str:
    return get_display(str(text).strip())


def _text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> int:
    left, _top, right, _bottom = draw.textbbox((0, 0), text, font=font)
    return right - left


def _wrap_visual_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    words = str(text).strip().split()
    if not words:
        return []

    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        visual_candidate = _visual_line(candidate)
        if current and _text_width(draw, visual_candidate, font) > max_width:
            lines.append(_visual_line(current))
            current = word
        else:
            current = candidate
    if current:
        lines.append(_visual_line(current))
    return lines


def _fit_font(size: int, minimum: int, draw: ImageDraw.ImageDraw, text: str, max_width: int) -> ImageFont.FreeTypeFont:
    for font_size in range(size, minimum - 1, -2):
        font = ImageFont.truetype(str(FONT_PATH), font_size)
        if _text_width(draw, _visual_line(text), font) <= max_width:
            return font
    return ImageFont.truetype(str(FONT_PATH), minimum)


def bake_landscape_visual(source: Path, target: Path, lines: list[str]) -> None:
    with Image.open(source) as image:
        contained = ImageOps.contain(image.convert("RGB"), CANVAS_SIZE, Image.Resampling.LANCZOS)

    canvas = Image.new("RGB", CANVAS_SIZE, "#111820")
    canvas.paste(contained, ((CANVAS_SIZE[0] - contained.width) // 2, (CANVAS_SIZE[1] - contained.height) // 2))

    overlay = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle((0, 0, PANEL_WIDTH, CANVAS_SIZE[1]), fill=(8, 12, 20, 232))

    max_text_width = PANEL_WIDTH - (PANEL_PADDING_X * 2)
    title = str(lines[0]).strip() if lines else ""
    title_font = _fit_font(52, 34, draw, title, max_text_width)
    body_font = ImageFont.truetype(str(FONT_PATH), 30)

    if title:
        title_lines = _wrap_visual_text(draw, title, title_font, max_text_width)[:2]
        y = TITLE_TOP
        for line in title_lines:
            draw.text((PANEL_PADDING_X, y), line, font=title_font, fill="white", anchor="la")
            y += title_font.size + 10
    else:
        y = BODY_TOP

    body_start = max(BODY_TOP, y + 12)
    body_lines: list[str] = []
    for source_line in lines[1:]:
        body_lines.extend(_wrap_visual_text(draw, source_line, body_font, max_text_width))

    line_height = body_font.size + 10
    max_lines = max(1, (BODY_BOTTOM - body_start) // line_height)
    for index, line in enumerate(body_lines[:max_lines]):
        draw.text((PANEL_WIDTH - PANEL_PADDING_X, body_start + (index * line_height)), line, font=body_font, fill="white", anchor="ra")

    Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB").save(target, quality=95)

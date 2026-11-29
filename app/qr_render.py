"""Rendu des modules d'un QR code avec formes et degrade.

Segno ne sait produire que des carres pleins monochromes. Ce module prend les
zones sombres de la matrice et les redessine lui-meme : a l'ecran comme a
l'impression, un style choisi dans l'editeur doit etre exactement celui du
fichier exporte. Deux regles de securite :

- les trois reperes de position (les yeux) ne sont jamais stylises. Ce sont eux
  que le decodeur detecte en premier ; les arrondir fait perdre un telephone
  sur deux en basse lumiere ;
- la quiet zone de 4 modules est preservee : le dessin est decale, jamais
  rogne.
"""

from __future__ import annotations

import math

import segno
from PIL import Image, ImageDraw

from .models import QrStyle

QUIET_ZONE = 4


def matrix(payload: str) -> list[list[bool]]:
    """Matrice de modules, sans quiet zone, correction d'erreur H."""

    qr = segno.make(payload, error="h", micro=False)
    rows = list(qr.matrix)
    return [[bool(cell) for cell in row] for row in rows]


def finder_origins(size: int) -> list[tuple[int, int]]:
    """Coins haut-gauche des trois reperes de position (7x7 modules)."""

    return [(0, 0), (size - 7, 0), (0, size - 7)]


def _in_finder(col: int, row: int, size: int) -> bool:
    for x0, y0 in finder_origins(size):
        if x0 - 1 <= col <= x0 + 7 and y0 - 1 <= row <= y0 + 7:
            return True
    return False


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _lerp(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
    )


class Paint:
    """Degrade lineaire projete sur la diagonale du symbole.

    rotation=0 va de gauche a droite, 90 de haut en bas, 45 en diagonale
    descendante : c'est la convention de qr-code-styling cote navigateur, pour
    que l'apercu et le fichier livre ne divergent pas.
    """

    def __init__(self, style: QrStyle, modules: int) -> None:
        self.color1 = _hex_to_rgb(style.dots.color)
        gradient = style.dots.gradient
        self.color2 = _hex_to_rgb(gradient.color2) if gradient else self.color1
        self.angle = math.radians(gradient.rotation if gradient else 0)
        self.span = max(1, modules - 1)

    def at(self, col: int, row: int) -> tuple[int, int, int]:
        if self.color1 == self.color2:
            return self.color1
        x = col / self.span - 0.5
        y = row / self.span - 0.5
        projection = x * math.cos(self.angle) + y * math.sin(self.angle) + 0.5
        return _lerp(self.color1, self.color2, min(1.0, max(0.0, projection)))


def _module_shape(draw: ImageDraw.ImageDraw, box: list[int], kind: str, fill) -> None:
    x0, y0, x1, y1 = box
    if kind == "square":
        draw.rectangle(box, fill=fill)
    elif kind == "dots":
        inset = max(1, (x1 - x0) // 8)
        draw.ellipse([x0 + inset, y0 + inset, x1 - inset, y1 - inset], fill=fill)
    elif kind == "classy":
        radius = int((x1 - x0) * 0.45)
        draw.rounded_rectangle([x0, y0, x1 - int((x1 - x0) * 0.35), y1], radius=radius, fill=fill)
        draw.rounded_rectangle([x0, y0, x1, y1 - int((y1 - y0) * 0.35)], radius=radius, fill=fill)
    else:  # rounded, classy-rounded, extra-rounded
        # Un module de 8 px ne peut pas porter un rayon de 4 px : a 0.5 on
        # obtient un disque, donc la meme chose que "dots". Les arrondis
        # restent des carres adoucis.
        ratio = {"rounded": 0.32, "classy-rounded": 0.45, "extra-rounded": 0.5}[kind]
        draw.rounded_rectangle(box, radius=max(1, int((x1 - x0) * ratio)), fill=fill)


def render_modules(
    payload: str,
    style: QrStyle,
    module_px: int,
    logo_cutout: int = 0,
) -> Image.Image:
    """Image RGB du symbole complet, quiet zone incluse.

    `logo_cutout` (en modules, rayon) creuse un carre central net : le logo
    collera dessus sans melange de pixels.
    """

    grid = matrix(payload)
    modules = len(grid)
    side = (modules + 2 * QUIET_ZONE) * module_px
    image = Image.new("RGB", (side, side), style.background.color)
    draw = ImageDraw.Draw(image)
    paint = Paint(style, modules)
    offset = QUIET_ZONE * module_px

    # 1. modules de donnees
    for row, line in enumerate(grid):
        for col, dark in enumerate(line):
            if not dark or _in_finder(col, row, modules):
                continue
            x = offset + col * module_px
            y = offset + row * module_px
            box = [x, y, x + module_px - 1, y + module_px - 1]
            _module_shape(draw, box, style.dots.type, paint.at(col, row))

    # 2. yeux, toujours carres : anneau de 7 modules, coeur de 3
    eye_color = _hex_to_rgb(style.corners.color or style.dots.color)
    for x0, y0 in finder_origins(modules):
        x = offset + x0 * module_px
        y = offset + y0 * module_px
        draw.rectangle([x, y, x + 7 * module_px - 1, y + 7 * module_px - 1], fill=eye_color)
        # fond interieur de l'anneau
        draw.rectangle(
            [x + module_px, y + module_px, x + 6 * module_px - 1, y + 6 * module_px - 1],
            fill=style.background.color,
        )
        # coeur
        draw.rectangle(
            [x + 2 * module_px, y + 2 * module_px, x + 5 * module_px - 1, y + 5 * module_px - 1],
            fill=eye_color,
        )

    # 3. decoupe pour un logo central
    if logo_cutout > 0:
        center = side // 2
        half = logo_cutout * module_px
        draw.rectangle([center - half, center - half, center + half, center + half], fill=style.background.color)

    return image

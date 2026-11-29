"""Marque Kaaru : un K construit sur la grille du QR.

Un module de QR est un carre. Plutot que de tracer une lettre libre, le K est
bati a partir de blocs alignes : un montant a gauche, deux diagonales qui
partent du milieu. Il se lit comme une lettre a 16 px et comme un symbole a
cote du mot.

La geometrie n'est ecrite qu'une fois (`MARK_SHAPES`) et sert a deux rendus :
SVG pour l'en-tete et le favicon vectoriel, PNG pour l'onglet et les partages.
Un logo qui vit a deux endroits finit toujours par diverger.
"""

from __future__ import annotations

import io

from PIL import Image, ImageDraw

MARK_SIZE = 64

# Coordonnees absolues dans une boite de 64. Une forme est soit un rectangle
# arrondi ("rect", x, y, largeur, hauteur, rayon), soit un polygone.
MARK_SHAPES: tuple[tuple, ...] = (
    ("rect", 11, 8, 10, 48, 2.5),
    ("poly", [(21, 31), (43, 8), (55, 8), (21, 43)]),
    ("poly", [(21, 33), (55, 56), (43, 56), (21, 45)]),
)


def _svg_shapes() -> str:
    parts = []
    for shape in MARK_SHAPES:
        if shape[0] == "rect":
            _, x, y, width, height, radius = shape
            parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}"/>')
        else:
            points = " ".join(f"{x} {y}" for x, y in shape[1])
            parts.append(f'<path d="M{points} Z"/>')
    return "".join(parts)


def mark_svg(color: str = "currentColor") -> str:
    """Marque seule, pour l'en-tete et le favicon."""

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {MARK_SIZE} {MARK_SIZE}" '
        f'role="img" aria-label="Kaaru"><g fill="{color}">{_svg_shapes()}</g></svg>'
    )


def mark_png(size: int = 512, fg: str = "#1C4034", bg: str = "#F6F2E7") -> bytes:
    """Favicon carre. Fond plein : une marque sans fond disparait dans les
    onglets sombres, et un favicon doit se lire a 16 px."""

    scale = 8
    side = size * scale
    canvas = Image.new("RGB", (side, side), bg)
    draw = ImageDraw.Draw(canvas)
    factor = side * 0.62 / MARK_SIZE
    offset = (side - MARK_SIZE * factor) / 2

    def place(value: float) -> float:
        return offset + value * factor

    for shape in MARK_SHAPES:
        if shape[0] == "rect":
            _, x, y, width, height, radius = shape
            draw.rounded_rectangle(
                [place(x), place(y), place(x + width), place(y + height)],
                radius=radius * factor,
                fill=fg,
            )
        else:
            draw.polygon([(place(x), place(y)) for x, y in shape[1]], fill=fg)

    out = io.BytesIO()
    canvas.resize((size, size), Image.Resampling.LANCZOS).save(out, format="PNG", optimize=True)
    return out.getvalue()


if __name__ == "__main__":  # pragma: no cover - generation ponctuelle
    import pathlib

    here = pathlib.Path(__file__).parent
    (here / "kaaru-mark.svg").write_text(mark_svg("#1C4034"), encoding="utf-8")
    (here / "favicon.png").write_bytes(mark_png(256))
    print("assets ecrits dans", here)

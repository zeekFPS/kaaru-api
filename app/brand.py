"""Marque Kaaru : un K bati sur la grille du QR, et le mot qui l'accompagne.

Un module de QR est un carre. Plutot que de dessiner une lettre libre, le K est
construit sur cette grille : deux montants et deux diagonales, huit modules de
cote. Le resultat se lit comme une lettre et comme un symbole, ce qu'une marque
de produit QR peut pretendre etre.

La geometrie n'est ecrite qu'une fois (`MARK_SHAPES`) et sert a deux rendus :
SVG pour l'en-tete et le favicon vectoriel, PNG pour l'onglet et les partages.
Un logo qui vit a deux endroits finit toujours par diverger.
"""

from __future__ import annotations

import io

from PIL import Image, ImageDraw

MARK_SIZE = 64
UNIT = 6
ORIGIN = (MARK_SIZE - 8 * UNIT) // 2  # 8 px de marge de chaque cote


def _x(module: float) -> float:
    return ORIGIN + module * UNIT


# Chaque forme : ("rect", x, y, w, h, rx) ou ("poly", [(x, y), ...]) en modules.
MARK_SHAPES: tuple[tuple, ...] = (
    ("rect", 0, 0, 1.6, 8, 0.4),
    ("poly", [(1.6, 3.1), (4.9, 0), (6.5, 0), (3.5, 4.4)]),
    ("poly", [(4.1, 3.6), (6.5, 8), (4.9, 8), (1.6, 5.0)]),
    ("rect", 6.4, 0, 1.6, 4.0, 0.4),
    ("rect", 6.4, 4.4, 1.6, 3.6, 0.4),
)


def _svg_shapes() -> str:
    out = []
    for shape in MARK_SHAPES:
        if shape[0] == "rect":
            _, x, y, w, h, rx = shape
            out.append(
                f'<rect x="{_x(x)}" y="{_x(y)}" width="{w * UNIT}" height="{h * UNIT}" rx="{rx}"/>'
            )
        else:
            points = " ".join(f"{_x(a)} {_x(b)}" for a, b in shape[1])
            out.append(f'<path d="M{points} Z"/>')
    return "".join(out)


def mark_svg(color: str = "currentColor") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {MARK_SIZE} {MARK_SIZE}" '
        f'role="img" aria-label="Kaaru"><g fill="{color}">{_svg_shapes()}</g></svg>'
    )


def lockup_svg(word: str, color: str = "currentColor") -> str:
    """Marque et mot sur une ligne, boite de 240x64."""

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 64" role="img" aria-label="{word}">'
        f'<g fill="{color}">{_svg_shapes()}</g>'
        f'<text x="76" y="47" fill="{color}" font-size="38" letter-spacing="-1.2">{word}</text>'
        "</svg>"
    )


def mark_png(size: int = 512, fg: str = "#14281d", bg: str = "#f4f1ea") -> bytes:
    """Favicon carre. Fond plein : une marque sans fond disparait dans les
    onglets sombres, et un favicon doit se lire a 16 px."""

    scale = 8
    side = size * scale
    canvas = Image.new("RGB", (side, side), bg)
    draw = ImageDraw.Draw(canvas)
    k = side * 0.58 / MARK_SIZE
    dx = (side - MARK_SIZE * k) / 2

    def px(v: float) -> float:
        return dx + v * k

    for shape in MARK_SHAPES:
        if shape[0] == "rect":
            _, x, y, w, h, rx = shape
            draw.rounded_rectangle(
                [px(_x(x)), px(_x(y)), px(_x(x + w)), px(_x(y + h))],
                radius=rx * k,
                fill=fg,
            )
        else:
            draw.polygon([(px(_x(a)), px(_x(b))) for a, b in shape[1]], fill=fg)

    out = io.BytesIO()
    canvas.resize((size, size), Image.Resampling.LANCZOS).save(out, format="PNG", optimize=True)
    return out.getvalue()


if __name__ == "__main__":  # pragma: no cover - generation ponctuelle
    import pathlib

    here = pathlib.Path(__file__).parent
    (here / "kaaru-mark.svg").write_text(mark_svg("#14281d"), encoding="utf-8")
    (here / "kaaru-lockup.svg").write_text(lockup_svg("Kaaru", "#14281d"), encoding="utf-8")
    (here / "favicon.png").write_bytes(mark_png(256))
    print("assets ecrits dans", here)

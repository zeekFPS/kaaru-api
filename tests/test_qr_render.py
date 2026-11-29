"""Formes et degrade : ce que l'utilisateur choisit doit se retrouver dans le fichier.

Le contrat teste ici est celui de la promesse produit : un style rendu sur le
serveur doit rester decodable, et le degrade doit produire reellement deux
teintes differentes (il a longtemps ete ignore, l'apercu mentait).
"""

from __future__ import annotations

from app.models import BackgroundOptions, DotsOptions, Gradient, QrStyle
from app.qr import decode_at_capture_size, decode_png, render_png, render_svg, verify

PAYLOAD = "https://kaaru.local/r/degrad"


def _pixels(png: bytes, region=None) -> set[tuple[int, int, int]]:
    from PIL import Image

    image = Image.open(__import__("io").BytesIO(png)).convert("RGB")
    if region:
        image = image.crop(region)
    return {tuple(color) for _, color in (image.getcolors(image.width * image.height) or [])}


def test_gradient_is_actually_rendered() -> None:
    style = QrStyle(
        dots=DotsOptions(color="#0f5132", gradient=Gradient(type="linear", rotation=45, color2="#7fb069"))
    )
    png = render_png(PAYLOAD, style, size_px=640)
    # Sans degrade, l'image ne contiendrait que deux couleurs (modules et fond).
    assert len(_pixels(png)) > 8


def test_flat_color_stays_flat() -> None:
    style = QrStyle(dots=DotsOptions(color="#0f5132"))
    png = render_png(PAYLOAD, style, size_px=640)
    assert len(_pixels(png)) <= 2


def test_gradient_still_decodes_at_capture_size() -> None:
    style = QrStyle(
        dots=DotsOptions(type="rounded", color="#0f5132", gradient=Gradient(color2="#4f8f5f"))
    )
    png = render_png(PAYLOAD, style, size_px=640)
    ok, decoded, _ = verify(png, PAYLOAD)
    assert ok, decoded
    assert PAYLOAD in decode_at_capture_size(png) and PAYLOAD in decode_png(png)


def test_dot_shapes_keep_the_three_finders_square() -> None:
    # Le coin haut-gauche du repere doit rester plein : un oeil stylise en
    # pointille casse la detection sur beaucoup de lecteurs.
    style = QrStyle(dots=DotsOptions(type="dots", color="#111827"))
    png = render_png(PAYLOAD, style, size_px=640)
    from PIL import Image

    image = Image.open(__import__("io").BytesIO(png)).convert("RGB")
    quiet = 4
    scale = image.width // (len(__import__("app.qr_render", fromlist=["matrix"]).matrix(PAYLOAD)) + 2 * quiet)
    px = image.getpixel((quiet * scale + 3 * scale, quiet * scale + 3 * scale))
    assert px == (17, 24, 39)


def test_every_shape_with_gradient_decodes() -> None:
    for shape in ("square", "rounded", "dots", "classy", "classy-rounded", "extra-rounded"):
        style = QrStyle(dots=DotsOptions(type=shape, color="#111827", gradient=Gradient(color2="#3b6d4a")))
        png = render_png(PAYLOAD, style, size_px=480)
        assert PAYLOAD in decode_at_capture_size(png), shape


def test_svg_renders_shapes_not_a_single_path() -> None:
    style = QrStyle(dots=DotsOptions(type="dots", color="#111827"))
    svg = render_svg(PAYLOAD, style)
    assert "<circle" in svg
    assert "base64" not in svg


def test_dark_background_with_pale_dots_is_refused_by_the_verifier() -> None:
    # Inverse (modules clairs sur fond sombre) : zbar ne le lit pas, la
    # verification doit donc refuser l'export plutot que livrer un code illisible.
    style = QrStyle(dots=DotsOptions(color="#f4f1ea"), background=BackgroundOptions(color="#14281d"))
    png = render_png(PAYLOAD, style, size_px=640)
    ok, _, _ = verify(png, PAYLOAD)
    assert ok is False

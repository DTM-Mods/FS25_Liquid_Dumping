"""Makes the mod icon and the shop picture from the Blender render (tools/blender/render_store.py).

    python tools/make_icons.py <store_raw.png> <icon_raw.png> [--preview-only]

Writes (ModHub rules, PKG-004):
    icon_LiquidDumping.dds                       512 x 512, BC1 (DXT1), no mipmaps, model centered on a plain background
    placeables/liquidDrain/store_liquidDrain.dds 512 x 512, BC3 (DXT5), no mipmaps, transparent, bottom-aligned
and PNG previews of both in docs/previews/icons/.
"""
import pathlib
import sys

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
SIZE = 512


def fit(model, box_w, box_h):
    scale = min(box_w / model.width, box_h / model.height)
    return model.resize((max(1, round(model.width * scale)), max(1, round(model.height * scale))), Image.LANCZOS)


def background():
    """A plain studio gradient, light gray at the top to a darker gray at the bottom."""
    bg = Image.new("RGB", (SIZE, SIZE))
    d = ImageDraw.Draw(bg)
    top, bottom = (196, 200, 204), (128, 132, 136)
    for y in range(SIZE):
        t = y / (SIZE - 1)
        d.line([(0, y), (SIZE, y)], fill=tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return bg


def main():
    raw = Image.open(sys.argv[1]).convert("RGBA")
    model = raw.crop(raw.getchannel("A").getbbox())
    previews = ROOT / "docs" / "previews" / "icons"
    previews.mkdir(parents=True, exist_ok=True)

    # shop picture: transparent, bottom-aligned, centered
    store = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    m = fit(model, SIZE - 24, SIZE - 24)
    store.alpha_composite(m, ((SIZE - m.width) // 2, SIZE - m.height - 4))
    # icon: the closer view (pump and manholes) on the background, filling the square
    icon = background().convert("RGBA")
    close = Image.open(sys.argv[2]).convert("RGBA").resize((SIZE, SIZE), Image.LANCZOS)
    icon.alpha_composite(close)
    icon = icon.convert("RGB")

    store.save(previews / "store_liquidDrain.png")
    icon.save(previews / "icon_LiquidDumping.png")
    print("previews in", previews)
    if "--preview-only" in sys.argv:
        return
    icon.save(ROOT / "icon_LiquidDumping.dds", pixel_format="DXT1")
    store.save(ROOT / "placeables" / "liquidDrain" / "store_liquidDrain.dds", pixel_format="DXT5")
    print("wrote icon_LiquidDumping.dds and placeables/liquidDrain/store_liquidDrain.dds")


if __name__ == "__main__":
    main()

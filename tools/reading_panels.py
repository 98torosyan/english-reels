"""A reading's 6-scene sheet -> six 4K pictures assets/reading/<id>/1.jpg … 6.jpg (cut at the white gutters, sharpened
with Real-ESRGAN half and half with Lanczos, colours brought together), so the picture can change with the text.
Usage: python tools/reading_panels.py <reading-id> <sheet.png>"""
import shutil, sys
from pathlib import Path
import numpy as np, torch
from PIL import Image
from spandrel import ModelLoader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from upscale_panels import panels, harmonise   # noqa: E402


def keep_shape(sheet):
    """Cut the six-panel grid (3 × 2 or 2 × 3) at its white gutters keeping each panel's own shape (wide panels stay wide: the reel shows
    a wide 1080 × 760 picture, so nothing important is cropped away). None when the gutters are not clear."""
    im = Image.open(sheet).convert("RGB"); W, H = im.size; white = np.asarray(im).min(axis=2) > 232

    def cuts(line, n, k=None):
        idx = np.where(line > 0.9)[0]; runs = []
        for i in idx:
            if runs and i == runs[-1][1] + 1: runs[-1][1] = i
            else: runs.append([i, i])
        runs = [r for r in runs if 0 < r[0] and r[1] < n - 1]
        if k is not None and len(runs) != k - 1: return None
        edges = [0] + [x for r in runs for x in (r[0], r[1] + 1)] + [n]
        return [(edges[j], edges[j + 1]) for j in range(0, len(edges), 2)]
    xs, ys = cuts(white.mean(axis=0), W), cuts(white.mean(axis=1), H)   # 3 × 2 or 2 × 3
    if not xs or not ys or len(xs) * len(ys) != 6: return None
    return [im.crop((x0 + 2, y0 + 2, x1 - 2, y1 - 2)) for y0, y1 in ys for x0, x1 in xs]


def fit_wide(im, side=0.06, paper=(0xF4, 0xEF, 0xE4)):
    """A very wide panel would lose its sides in the reel's 1.42 picture box. Keep it nearly whole at the top and let the
    space under it melt into the page colour (the reel fades the bottom of the picture into the page anyway)."""
    from PIL import ImageFilter
    w, h = im.size
    if w / h < 1.6: return im
    c = round(w * side); im = im.crop((c, 0, w - c, h)); w = im.width; H = round(w / 1.42)
    bg = np.asarray(im.transpose(Image.FLIP_TOP_BOTTOM).resize((w, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(50))).astype(np.float32)
    t = np.clip((np.arange(H) - h * 0.8) / (H - h * 0.8), 0, 1)[:, None, None]; t = 0.35 + 0.65 * t
    bg = Image.fromarray((bg * (1 - t) + np.array(paper, np.float32) * t).astype("uint8"))
    m = np.ones((h, w), np.float32); f = min(120, h // 4); m[-f:] *= np.linspace(1, 0, f)[:, None]
    bg.paste(im, (0, 0), Image.fromarray((m * 255).astype("uint8")))
    return bg.resize((2160, round(2160 / 1.42)), Image.LANCZOS)


def place(im, x, y, h, paper=(0xF4, 0xEF, 0xE4)):
    """Move a panel's art inside the reel's 1.42 picture box (e.g. away from the title badge at the top left): the art is
    scaled to h, set at x, y and melted on every side into a blurred, paper-tinted copy of itself."""
    from PIL import ImageFilter
    W, H = 2160, round(2160 / 1.42)
    art = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    art = art.crop((0, 0, min(art.width, W - x), art.height))   # never squashed: what runs past the right edge is cut off
    bg = np.asarray(im.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(110))).astype(np.float32)
    bg = Image.fromarray((bg * 0.35 + np.array(paper, np.float32) * 0.65).astype("uint8"))
    f = 140; m = np.ones((art.height, art.width), np.float32)
    ramp = np.linspace(0, 1, f)
    if x > 0: m[:, :f] *= ramp[None, :]
    if x + art.width < W: m[:, -f:] *= ramp[::-1][None, :]
    if y > 0: m[:f, :] *= ramp[:, None]
    if y + art.height < H: m[-f:, :] *= ramp[::-1][:, None]
    bg.paste(art, (x, y), Image.fromarray((m * 255).astype("uint8")))
    return bg


def main():
    rid, sheet = sys.argv[1], Path(sys.argv[2])
    dest = ROOT / "assets" / "reading" / rid; dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(sheet, dest / "sheet.png")
    torch.set_num_threads(int(__import__("os").environ.get("THREADS", "2")))
    net = ModelLoader().load_from_file(str(ROOT / "weights" / "realesr-animevideov3.pth")).eval()
    boxes = dest / "cuts.json"   # a sheet with its own layout (e.g. five panels of different sizes): the boxes are given
    if boxes.exists():
        im = Image.open(dest / "sheet.png").convert("RGB")
        ps = [im.crop(tuple(b)) for b in __import__("json").loads(boxes.read_text())["boxes"]]
    else:
        ps = keep_shape(dest / "sheet.png") or list(panels(dest / "sheet.png"))
    if boxes.exists(): pass
    elif len(ps) != 6:   # gutters not found (a snowy or very light picture): cut the 3 × 2 grid evenly, a little inside each cell
        im = Image.open(dest / "sheet.png").convert("RGB"); W, H = im.size; cw, ch = W / 3, H / 2; m = 0.02
        ps = [im.crop((round(c * cw + cw * m), round(r * ch + ch * m), round((c + 1) * cw - cw * m), round((r + 1) * ch - ch * m)))
              for r in range(2) for c in range(3)]
        print(rid, "even grid cut")

    def up(p):
        x = torch.from_numpy(np.asarray(p.convert("RGB")).copy()).permute(2, 0, 1).float().div(255).unsqueeze(0)
        with torch.inference_mode():
            y = net(x).clamp(0, 1)[0].permute(1, 2, 0).mul(255).round().byte().numpy()
        return Image.fromarray(y)

    out = []
    for p in ps:
        size = (2160, round(2160 * p.height / p.width))
        a = up(p).resize(size, Image.LANCZOS)
        out.append(Image.blend(a, p.convert("RGB").resize(size, Image.LANCZOS), 0.35))
    moves = dest / "place.json"   # {"6": [x, y, h]}: a panel whose face would sit under the title badge
    moves = __import__("json").loads(moves.read_text()) if moves.exists() else {}
    for k, a in enumerate(harmonise(out, .5), 1):
        (place(a, *moves[str(k)]) if str(k) in moves else fit_wide(a)).save(dest / f"{k}.jpg", quality=93)
    print(rid, len(out), "pictures")


if __name__ == "__main__":
    main()

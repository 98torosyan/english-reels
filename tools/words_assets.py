"""Word sets: cut the 3 x 4 picture sheet into 12 sharp pictures and make the voice clips.

    python tools/words_assets.py pictures   # assets/words/<id>/01.jpg … 12.jpg (full Real-ESRGAN anime model, 4x)
A set may carry "keep_size": true (opposites: a small thing stays small in its square) and "colour": 1.15
(a gentle lift of colour and contrast on the drawing only, the plain background stays as it is).
    python tools/words_assets.py voices     # intro.mp3, 01.mp3 … 12.mp3 (each word said twice), outro.mp3
Only what is missing is made.
"""
import asyncio, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "reels/data/words.json").read_text(encoding="utf-8"))


def cells(im, cols=3, rows=4, keep_size=False):
    """Cut the sheet along the white gutters, then put each object in the middle of its own square with an even
    margin of its own background, so nothing touches an edge and no line of a neighbouring tile shows."""
    import numpy as np
    from PIL import Image, ImageFilter
    im = im.convert("RGB"); a = np.asarray(im).astype(int); white = a.min(axis=2) > 232

    def lines(v, n):
        idx = [i for i, x in enumerate(v) if x > 0.96]; groups = []
        for i in idx:
            if groups and i == groups[-1][1] + 1: groups[-1][1] = i
            else: groups.append([i, i])
        inner = [g for g in groups if 0.08 < (g[0] + g[1]) / 2 / len(v) < 0.92]
        return inner if len(inner) == n - 1 else None

    W, H = im.size
    vx, vy = lines(white.mean(axis=0), cols), lines(white.mean(axis=1), rows)
    xs = [0] + [c for g in vx for c in g] + [W] if vx else [round(W * k / cols) for k in range(cols + 1) for _ in (0, 1)][1:-1]
    ys = [0] + [c for g in vy for c in g] + [H] if vy else [round(H * k / rows) for k in range(rows + 1) for _ in (0, 1)][1:-1]
    out = []
    for r in range(rows):
        for c in range(cols):
            x0, y0, x1, y1 = xs[2 * c], ys[2 * r], xs[2 * c + 1], ys[2 * r + 1]
            # step inside the tile until no gutter white is left on any side
            cell = a[y0:y1, x0:x1]; h, w = cell.shape[:2]; t = l = 0; b, rr = h, w
            while t < h // 6 and (cell[t].min(axis=1) > 236).mean() > 0.3: t += 1
            while b > h - h // 6 and (cell[b - 1].min(axis=1) > 236).mean() > 0.3: b -= 1
            while l < w // 6 and (cell[:, l].min(axis=1) > 236).mean() > 0.3: l += 1
            while rr > w - w // 6 and (cell[:, rr - 1].min(axis=1) > 236).mean() > 0.3: rr -= 1
            t, l, b, rr = t + 3, l + 3, b - 3, rr - 3
            tile = cell[t:b, l:rr]; th, tw = tile.shape[:2]
            ring = max(4, min(th, tw) // 30)
            border = np.concatenate([tile[:ring].reshape(-1, 3), tile[-ring:].reshape(-1, 3), tile[:, :ring].reshape(-1, 3), tile[:, -ring:].reshape(-1, 3)])
            bg = np.median(border, axis=0)
            if np.abs(border - bg).sum(axis=1).mean() > 30:   # a whole scene (sea, sky, snow), not one object on cream
                q = min(th, tw); y = (th - q) // 2; x = (tw - q) // 2
                out.append(Image.fromarray(tile[y:y + q, x:x + q].astype("uint8"))); continue
            if keep_size:   # the size of the thing is the meaning (big / small, long / short): keep the tile as drawn
                q = min(th, tw); y = (th - q) // 2; x = (tw - q) // 2
                out.append(Image.fromarray(tile[y:y + q, x:x + q].astype("uint8"))); continue
            mask = np.abs(tile - bg).sum(axis=2) > 48
            rows_on = np.where(mask.sum(axis=1) > max(3, tw * 0.004))[0]; cols_on = np.where(mask.sum(axis=0) > max(3, th * 0.004))[0]
            if len(rows_on) == 0: out.append(Image.fromarray(tile.astype("uint8"))); continue
            oy0, oy1, ox0, ox1 = rows_on[0], rows_on[-1] + 1, cols_on[0], cols_on[-1] + 1
            pad = round(0.03 * max(oy1 - oy0, ox1 - ox0))   # keep the soft shadow around the object
            cy0, cy1, cx0, cx1 = max(0, oy0 - pad), min(th, oy1 + pad), max(0, ox0 - pad), min(tw, ox1 + pad)
            piece = Image.fromarray(tile[cy0:cy1, cx0:cx1].astype("uint8"))
            side = round(max(oy1 - oy0, ox1 - ox0) / 0.80)    # the object fills 80 % of the square
            side = max(side, cy1 - cy0, cx1 - cx0)
            canvas = Image.new("RGB", (side, side), tuple(int(v) for v in bg))
            # soft edges, so the piece melts into the plain background; a side where the object itself touches stays sharp
            m = Image.new("L", piece.size, 0); f = max(6, side // 40)
            inner = (f if cx0 > 0 else 0, f if cy0 > 0 else 0, piece.width - (f if cx1 < tw else 0), piece.height - (f if cy1 < th else 0))
            m.paste(255, inner); m = m.filter(ImageFilter.GaussianBlur(f / 2))
            ox = (side - (ox1 - ox0)) // 2 - (ox0 - cx0); oy = (side - (oy1 - oy0)) // 2 - (oy0 - cy0)
            canvas.paste(piece, (ox, oy), m)
            out.append(canvas)
    return out


MODEL = "RealESRGAN_x4plus_anime_6B.pth"   # the full model: clean lines and clear colour on painted pictures


def lift(im, amount):
    """Richer colour and a little more contrast on the drawing only. The plain background (the colour around the edge)
    keeps its own tone, with a soft change between the two, so no halo or edge appears."""
    import numpy as np
    from PIL import Image, ImageEnhance, ImageFilter
    if not amount or abs(amount - 1) < 0.01: return im
    a = np.asarray(im).astype(float); ring = max(8, im.width // 40)
    bg = np.median(np.concatenate([a[:ring].reshape(-1, 3), a[-ring:].reshape(-1, 3), a[:, :ring].reshape(-1, 3), a[:, -ring:].reshape(-1, 3)]), axis=0)
    rich = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(amount)).enhance(1 + (amount - 1) * 0.35)
    m = Image.fromarray((np.clip((np.abs(a - bg).sum(axis=2) - 18) / 40, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(3))
    return Image.composite(rich, im, m)


def pictures():
    import numpy as np, torch
    from PIL import Image
    from spandrel import ModelLoader
    net = None
    for s in DATA["sets"]:
        d = ROOT / "assets/words" / s["id"]
        if not (d / "sheet.png").exists() or (d / "12.jpg").exists(): continue
        net = net or ModelLoader().load_from_file(str(ROOT / "weights" / MODEL)).eval()
        for k, p in enumerate(cells(Image.open(d / "sheet.png"), keep_size=s.get("keep_size", False)), 1):
            x = torch.from_numpy(np.asarray(p.convert("RGB")).copy()).permute(2, 0, 1).float().div(255).unsqueeze(0)
            with torch.inference_mode():
                y = net(x).clamp(0, 1)[0].permute(1, 2, 0).mul(255).round().byte().numpy()
            big = Image.fromarray(y).resize((1600, 1600), Image.LANCZOS)
            big = Image.blend(big, p.convert("RGB").resize(big.size, Image.LANCZOS), 0.15)   # a little of the original keeps the painted texture
            lift(big, s.get("colour", 1)).save(d / f"{k:02d}.jpg", quality=95)
        print(s["id"], "12 pictures")


def trim(mp3):
    """Cut the silence the voice service leaves before and after the word, keeping a short natural edge."""
    tmp = mp3.with_suffix(".t.mp3")
    edge = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12,areverse"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-af", edge, "-b:a", "160k", str(tmp)], check=True)
    tmp.replace(mp3)


def voices():
    sys.path.insert(0, str(ROOT / "voices"))
    from make_voice import synth
    for s in DATA["sets"]:
        d = ROOT / "assets/words" / s["id"]; d.mkdir(parents=True, exist_ok=True)
        jobs = [("intro", s["intro"])] + [(f"{k:02d}", f"{w[0][:1].upper() + w[0][1:]}.") for k, w in enumerate(s["words"], 1)] + [("outro", s["outro"])]
        # voices.json keeps the text each clip says: when a word changes, its old clip is made again (8 Dec: "read"
        # kept the voice of "cook" because the file already existed). A clip made before this log is taken as right.
        log_f = d / "voices.json"
        log = json.loads(log_f.read_text(encoding="utf-8")) if log_f.exists() else {}
        before = dict(log)
        for name, text in jobs:
            mp3 = d / f"{name}.mp3"
            if mp3.exists() and log.get(name, text) == text:
                log[name] = text; continue
            asyncio.run(synth(text, DATA["voice"], "-8%", mp3))
            trim(mp3)
            log[name] = text
            print(s["id"], name)
        log = {k: log[k] for k, _ in jobs}
        if log != before: log_f.write_text(json.dumps(log, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    {"pictures": pictures, "voices": voices}[sys.argv[1]]()

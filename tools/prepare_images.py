"""Convert all referenced Hamidashi Creative BGs/EVs/SDs/CGs (432x286 box JPEG) and 2-layer FG sprites (cropped 256-color RGBA PNG)."""
from __future__ import annotations

import argparse
import concurrent.futures
import io
import json
import sys
from pathlib import Path

from PIL import Image

from pfs_vfs import PROJECT_ROOT, MergedVFS

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SCALE = 432 / 1280  # 0.3375
SCENE_BOX = (432, 286)
DEFAULT_BG_QUALITY = 20
DEFAULT_SPRITE_COLORS = 256

_WORKER_VFS: MergedVFS | None = None


def _get_vfs() -> MergedVFS:
    global _WORKER_VFS
    if _WORKER_VFS is None:
        _WORKER_VFS = MergedVFS(include_cn=True)
    return _WORKER_VFS


def quantize_rgba(im: Image.Image, colors: int) -> Image.Image:
    return im.convert("RGBA").quantize(colors=colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)


def _process_batch(args: tuple[str, list[dict], int, int]) -> list[dict]:
    kind, items, bg_quality, sprite_colors = args
    vfs = _get_vfs()
    dest_root = PROJECT_ROOT / "src"
    out_records = []

    for it in items:
        raw = vfs.read_bytes(it["vfsPath"])
        out_path = dest_root / it["watchPath"].lstrip("/")
        out_path.parent.mkdir(parents=True, exist_ok=True)

        with Image.open(io.BytesIO(raw)) as im:
            if kind == "bg":
                crop_rect = it.get("cropRect")
                if crop_rect:
                    im_copy = im.crop(tuple(crop_rect))
                else:
                    im_copy = im.copy()
                im_copy.thumbnail(SCENE_BOX, Image.Resampling.LANCZOS)
                rgb = Image.new("RGB", im_copy.size, (0, 0, 0))
                if im_copy.mode == "RGBA":
                    rgb.paste(im_copy, mask=im_copy.getchannel("A"))
                else:
                    rgb.paste(im_copy.convert("RGB"))
                rgb.save(out_path, format="JPEG", quality=bg_quality, optimize=True, progressive=False, subsampling=2)
                w, h = rgb.size
                cat = it["category"]
            elif kind == "body":
                y0, y1 = it["cropSrcY"]
                bw, bh = im.size
                y0 = max(0, min(y0, bh))
                y1 = max(y0 + 1, min(y1, bh))
                cropped = im.crop((0, y0, bw, y1))
                ww = max(1, round(bw * SCALE))
                wh = max(1, round((y1 - y0) * SCALE))
                resized = cropped.resize((ww, wh), Image.Resampling.LANCZOS)
                q_im = quantize_rgba(resized, sprite_colors)
                q_im.save(out_path, format="PNG", optimize=True, compress_level=9)
                w, h = ww, wh
                cat = "fg_body"
            else:  # face
                fw, fh = it["frameSize"]
                cropped = im.crop((0, 0, min(fw, im.width), min(fh, im.height)))
                ww = max(1, round(cropped.width * SCALE))
                wh = max(1, round(cropped.height * SCALE))
                resized = cropped.resize((ww, wh), Image.Resampling.LANCZOS)
                q_im = quantize_rgba(resized, sprite_colors)
                q_im.save(out_path, format="PNG", optimize=True, compress_level=9)
                w, h = ww, wh
                cat = "fg_face"

        out_records.append(
            {
                "category": cat,
                "watchPath": it["watchPath"],
                "size": [w, h],
                "bytes": out_path.stat().st_size,
            }
        )
    return out_records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bg-quality", type=int, default=DEFAULT_BG_QUALITY)
    parser.add_argument("--sprite-colors", type=int, default=DEFAULT_SPRITE_COLORS)
    args = parser.parse_args()

    plan = json.loads((PROJECT_ROOT / "probe/image_export_plan.json").read_text("utf-8"))
    img_dir = PROJECT_ROOT / "src/common/images"
    if img_dir.exists():
        for p in img_dir.rglob("*"):
            if p.is_file():
                p.unlink()
    img_dir.mkdir(parents=True, exist_ok=True)

    for name, color in (("bg_black.jpg", (0, 0, 0)), ("bg_white.jpg", (255, 255, 255))):
        Image.new("RGB", (432, 243), color).save(
            img_dir / name, format="JPEG", quality=args.bg_quality, optimize=True, progressive=False
        )

    tasks = []
    for kind, key in (("bg", "backgrounds"), ("body", "bodies"), ("face", "faces")):
        items = plan[key]
        if not items:
            continue
        chunk_n = max(1, (len(items) + 7) // 8)
        for i in range(0, len(items), chunk_n):
            tasks.append((kind, items[i : i + chunk_n], args.bg_quality, args.sprite_colors))

    records: list[dict] = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=8) as pool:
        for res in pool.map(_process_batch, tasks):
            records.extend(res)

    by_cat: dict[str, dict] = {}
    for cat in ("bg", "ev", "sd", "cg", "fg_body", "fg_face"):
        sub = [r for r in records if r["category"] == cat]
        by_cat[cat] = {
            "count": len(sub),
            "bytes": sum(r["bytes"] for r in sub),
            "maxSize": [max((r["size"][0] for r in sub), default=0), max((r["size"][1] for r in sub), default=0)],
        }

    special_bytes = sum((img_dir / fn).stat().st_size for fn in ("bg_black.jpg", "bg_white.jpg"))
    rep = {
        "sceneBox": list(SCENE_BOX),
        "bgQuality": args.bg_quality,
        "spritePaletteColors": args.sprite_colors,
        "specialBackdropsBytes": special_bytes,
        "categories": by_cat,
        "totalImages": len(records) + 2,
        "totalBytes": sum(r["bytes"] for r in records) + special_bytes,
    }
    stop1 = PROJECT_ROOT / "reports/stop1"
    stop1.mkdir(parents=True, exist_ok=True)
    (stop1 / "images.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), "utf-8")
    print("PREPARE_IMAGES_OK", json.dumps(rep, ensure_ascii=False))


if __name__ == "__main__":
    main()

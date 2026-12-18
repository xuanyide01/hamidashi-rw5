"""Build Totsu REDMI Watch 5 UI assets, circular icon, lossless main visual & reports/title.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from pfs_vfs import PROJECT_ROOT, MergedVFS

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

UI_DIR = PROJECT_ROOT / "src/common/ui"
TITLE_DIR = UI_DIR / "title"
BTN_DIR = UI_DIR / "btn"
COMMON_DIR = PROJECT_ROOT / "src/common"
REPORTS_DIR = PROJECT_ROOT / "reports"
STOP1_REP = REPORTS_DIR / "stop1"

for d in (UI_DIR, TITLE_DIR, BTN_DIR, COMMON_DIR, STOP1_REP):
    d.mkdir(parents=True, exist_ok=True)


def open_vfs_img(vfs: MergedVFS, rel: str) -> Image.Image:
    return Image.open(vfs.open_bytes_io(rel)).convert("RGBA")


def paste_clipped(canvas: Image.Image, overlay: Image.Image, x: int, y: int) -> None:
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    layer.paste(overlay, (x, y))
    canvas.alpha_composite(layer)


def build_circular_icon(vfs: MergedVFS, out_path: Path) -> None:
    """Create 192x192 circular RGBA icon from title/bg + title/char + CN logo."""
    bg = open_vfs_img(vfs, r"pc\ja\title\bg.png")  # 1280x720
    ch = open_vfs_img(vfs, r"pc\ja\title\char.png")  # 1184x694 at (186, 16)
    canvas = bg.copy()
    paste_clipped(canvas, ch, 186, 16)
    sq = canvas.crop((320, 0, 1040, 720)).resize((192, 192), Image.Resampling.LANCZOS)

    logo_sheet = open_vfs_img(vfs, r"pc\ja\title\logo.png")  # 656x768, top 256px is base CN logo
    logo = logo_sheet.crop((0, 0, 656, 256))
    bbox = logo.getbbox()
    if bbox:
        logo = logo.crop(bbox)
    tw = 160
    th = max(1, round(logo.height * tw / logo.width))
    logo_rs = logo.resize((tw, th), Image.Resampling.LANCZOS)

    lx = (192 - tw) // 2
    ly = 192 - th - 26
    alpha_mask = logo_rs.getchannel("A")
    glow = Image.new("RGBA", (tw + 8, th + 8), (255, 255, 255, 0))
    glow.paste(Image.new("RGBA", (tw, th), (255, 255, 255, 225)), (4, 4), alpha_mask)
    glow = glow.filter(ImageFilter.GaussianBlur(1.8))
    sq.alpha_composite(glow, (lx - 4, ly - 4))
    sq.alpha_composite(logo_rs, (lx, ly))

    mask = Image.new("L", (192, 192), 0)
    ImageDraw.Draw(mask).ellipse((4, 4, 187, 187), fill=255)
    ring = Image.new("RGBA", (192, 192), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((4, 4, 187, 187), outline=(228, 246, 255, 235), width=4)
    out = Image.new("RGBA", (192, 192), (0, 0, 0, 0))
    out.paste(sq, (0, 0), mask)
    out = Image.alpha_composite(out, ring)
    out.save(out_path, format="PNG", optimize=True)


def make_title_bg(vfs: MergedVFS, out_path: Path) -> int:
    bg = open_vfs_img(vfs, r"pc\ja\title\bg.png")  # 1280x720
    ch = open_vfs_img(vfs, r"pc\ja\title\char.png")  # x=186, y=16
    logo_sheet = open_vfs_img(vfs, r"pc\ja\title\logo.png")  # top 656x256
    logo = logo_sheet.crop((0, 0, 656, 256))

    comp = bg.copy()
    paste_clipped(comp, ch, 186, 16)

    alpha_m = logo.getchannel("A")
    glow = Image.new("RGBA", (logo.width + 12, logo.height + 12), (255, 255, 255, 0))
    glow.paste(Image.new("RGBA", logo.size, (255, 255, 255, 200)), (6, 6), alpha_m)
    glow = glow.filter(ImageFilter.GaussianBlur(2.6))
    paste_clipped(comp, glow, 609 - 6, 433 - 6)
    paste_clipped(comp, logo, 609, 433)

    watch = comp.resize((432, 243), Image.Resampling.LANCZOS).convert("RGB")
    watch = watch.filter(ImageFilter.UnsharpMask(radius=0.8, percent=45, threshold=2))
    watch.save(out_path, format="PNG", optimize=True, compress_level=9)
    return out_path.stat().st_size


def build_title_backgrounds(vfs: MergedVFS) -> list[dict]:
    for old in TITLE_DIR.glob("*"):
        if old.is_file():
            old.unlink()

    out_p = TITLE_DIR / "title_default.png"
    sz = make_title_bg(vfs, out_p)
    return [
        {
            "id": "default",
            "label": "主视觉",
            "src": "/common/ui/title/title_default.png",
            "unlockExpr": "true",
            "unlockDesc": "主视觉标题背景（高清无损）",
            "accentColor": "#1296db",
            "buttonTint": "#f2faff",
            "sourceAssets": ["pc/ja/title/bg.png", "pc/ja/title/char.png", "pc/ja/title/logo.png"],
            "bytes": sz,
        }
    ]


def build_ui_chrome(vfs: MergedVFS) -> dict:
    created = {}

    # 1. Title lower background (432x271) derived from pc/ja/title/bg.png pastel sky
    bg_src = open_vfs_img(vfs, r"pc\ja\title\bg.png")
    lower_src = bg_src.crop((0, 0, 1080, 678)).resize((432, 271), Image.Resampling.LANCZOS).convert("RGBA")
    wash = Image.new("RGBA", (432, 271), (244, 250, 255, 212))
    lower_comp = Image.alpha_composite(lower_src, wash).convert("RGB")
    draw_l = ImageDraw.Draw(lower_comp)
    draw_l.rectangle((0, 0, 431, 2), fill=(86, 184, 232))
    p_tl = UI_DIR / "title-lower-bg.jpg"
    lower_comp.save(p_tl, format="JPEG", quality=82, optimize=True, progressive=False)
    created["title-lower-bg.jpg"] = p_tl.stat().st_size

    # 2. Panel background (432x514) from clean watermark-free pc/ja/extra/bg99.png
    extra_bg = open_vfs_img(vfs, r"pc\ja\extra\bg99.png")
    crop_w = round(720 * 432 / 514)
    cx0 = (1280 - crop_w) // 2
    panel = extra_bg.crop((cx0, 0, cx0 + crop_w, 720)).resize((432, 514), Image.Resampling.LANCZOS)
    panel = Image.alpha_composite(panel, Image.new("RGBA", (432, 514), (248, 252, 255, 155))).convert("RGB")
    p_pb = UI_DIR / "panel-bg.jpg"
    panel.save(p_pb, format="JPEG", quality=78, optimize=True, progressive=False)
    created["panel-bg.jpg"] = p_pb.stat().st_size

    # 3. Dialogue box background (432x271) derived from original CN pc/ja/mw/mw.png
    mw_sheet = open_vfs_img(vfs, r"pc\ja\mw\mw.png")  # 1280x440
    mw_box = mw_sheet.crop((0, 0, 1280, 176)).resize((432, 271), Image.Resampling.LANCZOS)
    dlg_canvas = Image.new("RGBA", (432, 271), (246, 250, 254, 246))
    dlg_canvas.alpha_composite(mw_box)
    d_draw = ImageDraw.Draw(dlg_canvas, "RGBA")
    d_draw.rounded_rectangle((28, 30, 404, 192), radius=10, fill=(255, 255, 255, 224), outline=(86, 184, 232, 230), width=2)
    p_db = UI_DIR / "dialogue-bg.png"
    dlg_canvas.quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(
        p_db, format="PNG", optimize=True, compress_level=9
    )
    created["dialogue-bg.png"] = p_db.stat().st_size

    # 4. Choice bars (360x48) derived from original CN pc/ja/mw/select.png (560x148)
    sel_sheet = open_vfs_img(vfs, r"pc\ja\mw\select.png")
    sel_bar = sel_sheet.crop((0, 0, 560, 74)).resize((360, 48), Image.Resampling.LANCZOS)
    p_cb = UI_DIR / "choice-bar.png"
    sel_bar.quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(
        p_cb, format="PNG", optimize=True, compress_level=9
    )
    created["choice-bar.png"] = p_cb.stat().st_size

    sel_act = sel_sheet.crop((0, 74, 560, 148)).resize((360, 48), Image.Resampling.LANCZOS)
    p_cba = UI_DIR / "choice-bar-active.png"
    sel_act.quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(
        p_cba, format="PNG", optimize=True, compress_level=9
    )
    created["choice-bar-active.png"] = p_cba.stat().st_size

    # 5. Slice original CN title button icons from pc/ja/title/btn.png (480x288, col 1 is sky cyan-blue)
    for old_b in BTN_DIR.glob("*.png"):
        old_b.unlink()
    btn_sheet = open_vfs_img(vfs, r"pc\ja\title\btn.png")
    btn_specs = [(0, "start"), (1, "cont"), (4, "extra"), (3, "config")]
    for r_idx, bname in btn_specs:
        raw_crop = btn_sheet.crop((160, r_idx * 48, 320, (r_idx + 1) * 48))
        bbox = raw_crop.getbbox()
        trimmed = raw_crop.crop(bbox) if bbox else raw_crop
        canvas = Image.new("RGBA", (140, 44), (0, 0, 0, 0))
        ox = max(0, (140 - trimmed.width) // 2)
        oy = max(0, (44 - trimmed.height) // 2)
        canvas.alpha_composite(trimmed, (ox, oy))
        bp = BTN_DIR / f"{bname}.png"
        canvas.quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(
            bp, format="PNG", optimize=True, compress_level=9
        )
        created[f"btn/{bname}.png"] = bp.stat().st_size

    return created


def main():
    vfs = MergedVFS(include_cn=True)
    build_circular_icon(vfs, COMMON_DIR / "logo.png")
    title_entries = build_title_backgrounds(vfs)
    chrome_sizes = build_ui_chrome(vfs)

    title_report = {
        "sourceScript": "system/ui/title.lua + system/table/list_windows.tbl + system/table/list_windows_ja.tbl",
        "originalFlags": {
            "g.ame": "和泉天梨线通关标记",
            "g.hiy": "和泉妃爱线通关标记",
            "g.kan": "常磐华乃线通关标记",
            "g.asu": "锦亚澄线通关标记",
            "g.shi": "镰仓诗樱线通关标记",
        },
        "titleBgm": "sound\\bgm\\bgm37.ogg (titlebgm_title={\"bgm37\",\"bgm37\"})",
        "defaultId": "default",
        "switchMode": "main-visual-only",
        "backgrounds": title_entries,
    }
    (REPORTS_DIR / "title.json").write_text(json.dumps(title_report, ensure_ascii=False, indent=2), "utf-8")

    ui_rep = {
        "logoBytes": (COMMON_DIR / "logo.png").stat().st_size,
        "titleBgCount": len(title_entries),
        "titleBgBytes": sum(x["bytes"] for x in title_entries),
        "chromeAssets": chrome_sizes,
        "totalBytes": (COMMON_DIR / "logo.png").stat().st_size
        + sum(x["bytes"] for x in title_entries)
        + sum(chrome_sizes.values()),
    }
    (STOP1_REP / "ui.json").write_text(json.dumps(ui_rep, ensure_ascii=False, indent=2), "utf-8")
    print("PREPARE_UI_OK", json.dumps(ui_rep, ensure_ascii=False))


if __name__ == "__main__":
    main()

"""Build Hamidashi Creative REDMI Watch 5 UI assets, circular icon, 6 unlockable title backgrounds & reports/title.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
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


def build_circular_icon(vfs: MergedVFS, out_path: Path) -> None:
    """Create 192x192 circular RGBA icon from title/bg + title/char + CN logo."""
    bg = open_vfs_img(vfs, r"pc\ja\title\bg.png")
    ch = open_vfs_img(vfs, r"pc\ja\title\char.png")
    # Crop rightmost 1280x720 from bg (1680x720) to match final pan position
    canvas = bg.crop((400, 0, 1680, 720)).copy()
    canvas.alpha_composite(ch)
    # Focus square around center-right character + sky, resize 192x192
    sq = canvas.crop((320, 0, 1040, 720)).resize((192, 192), Image.Resampling.LANCZOS)

    logo_sheet = open_vfs_img(vfs, r"pc\ja\title\logo.png")
    # First row (0, 0, 576, 178) is main Chinese logo
    logo = logo_sheet.crop((0, 0, 576, 178))
    # Trim transparent margins
    bbox = logo.getbbox()
    if bbox:
        logo = logo.crop(bbox)
    tw = 158
    th = max(1, round(logo.height * tw / logo.width))
    logo_rs = logo.resize((tw, th), Image.Resampling.LANCZOS)

    lx = (192 - tw) // 2
    ly = 192 - th - 26
    alpha_mask = logo_rs.getchannel("A")
    glow = Image.new("RGBA", (tw + 8, th + 8), (255, 255, 255, 0))
    glow.paste(Image.new("RGBA", (tw, th), (255, 255, 255, 220)), (4, 4), alpha_mask)
    glow = glow.filter(ImageFilter.GaussianBlur(1.8))
    sq.alpha_composite(glow, (lx - 4, ly - 4))
    sq.alpha_composite(logo_rs, (lx, ly))

    mask = Image.new("L", (192, 192), 0)
    ImageDraw.Draw(mask).ellipse((4, 4, 187, 187), fill=255)
    ring = Image.new("RGBA", (192, 192), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((4, 4, 187, 187), outline=(255, 245, 250, 235), width=4)
    out = Image.new("RGBA", (192, 192), (0, 0, 0, 0))
    out.paste(sq, (0, 0), mask)
    out = Image.alpha_composite(out, ring)
    out.save(out_path, format="PNG", optimize=True)


def make_title_bg(base_1280: Image.Image, logo: Image.Image, out_path: Path) -> int:
    comp = base_1280.convert("RGBA").resize((1280, 720), Image.Resampling.LANCZOS)
    # Place CN logo cleanly at bottom-right matching ui_title01 (x=660, y=511 in 1280x720)
    logo_rs = logo.resize((576, 178), Image.Resampling.LANCZOS)
    alpha_m = logo_rs.getchannel("A")
    glow = Image.new("RGBA", (588, 190), (255, 255, 255, 0))
    glow.paste(Image.new("RGBA", (576, 178), (255, 255, 255, 200)), (6, 6), alpha_m)
    glow = glow.filter(ImageFilter.GaussianBlur(2.6))
    comp.alpha_composite(glow, (654, 505))
    comp.alpha_composite(logo_rs, (660, 511))
    watch = comp.resize((432, 243), Image.Resampling.LANCZOS).convert("RGB")
    watch = watch.filter(ImageFilter.UnsharpMask(radius=0.8, percent=55, threshold=2))
    watch.save(out_path, format="PNG", optimize=True, compress_level=9)
    return out_path.stat().st_size


def build_title_backgrounds(vfs: MergedVFS) -> list[dict]:
    for old in TITLE_DIR.glob("*"):
        if old.is_file():
            old.unlink()

    bg_wide = open_vfs_img(vfs, r"pc\ja\title\bg.png")  # 1680x720
    bg_end = bg_wide.crop((400, 0, 1680, 720))
    char_s = open_vfs_img(vfs, r"pc\ja\title\char_s.png")
    char_main = open_vfs_img(vfs, r"pc\ja\title\char.png")
    logo_sheet = open_vfs_img(vfs, r"pc\ja\title\logo.png")
    logo = logo_sheet.crop((0, 0, 576, 178))

    # Default title composition (matches ui_title01 in title.lua)
    def_comp = bg_end.copy()
    def_comp.alpha_composite(char_s)
    def_comp.alpha_composite(char_main)

    specs = [
        {
            "id": "default",
            "label": "主视觉",
            "unlockExpr": "true",
            "unlockDesc": "主视觉标题背景（高清无损）",
            "accentColor": "#e85d88",
            "buttonTint": "#fff4f8",
            "sourceAssets": ["pc/ja/title/bg.png", "pc/ja/title/char_s.png", "pc/ja/title/char.png", "pc/ja/title/logo.png"],
            "image": def_comp,
        },
    ]

    entries = []
    for sp in specs:
        out_p = TITLE_DIR / f"title_{sp['id']}.png"
        sz = make_title_bg(sp["image"], logo, out_p)
        entries.append(
            {
                "id": sp["id"],
                "label": sp["label"],
                "src": f"/common/ui/title/title_{sp['id']}.png",
                "unlockExpr": sp["unlockExpr"],
                "unlockDesc": sp["unlockDesc"],
                "accentColor": sp["accentColor"],
                "buttonTint": sp["buttonTint"],
                "sourceAssets": sp["sourceAssets"],
                "bytes": sz,
            }
        )
    return entries


def build_ui_chrome(vfs: MergedVFS) -> dict:
    created = {}

    # 1. Title lower background (432x271) derived from pc/ja/title/bg.png pastel sky & menu strip
    bg_wide = open_vfs_img(vfs, r"pc\ja\title\bg.png")
    lower_src = bg_wide.crop((0, 0, 1080, 678)).resize((432, 271), Image.Resampling.LANCZOS).convert("RGBA")
    wash = Image.new("RGBA", (432, 271), (255, 250, 253, 212))
    lower_comp = Image.alpha_composite(lower_src, wash).convert("RGB")
    draw_l = ImageDraw.Draw(lower_comp)
    draw_l.rectangle((0, 0, 431, 2), fill=(242, 166, 194))
    p_tl = UI_DIR / "title-lower-bg.jpg"
    lower_comp.save(p_tl, format="JPEG", quality=82, optimize=True, progressive=False)
    created["title-lower-bg.jpg"] = p_tl.stat().st_size

    # 2. Panel background (432x514) derived from pc/ja/extra/bg99.png (clean pattern without baked "EXTRA" watermark)
    extra_bg = open_vfs_img(vfs, r"pc\ja\extra\bg99.png")
    crop_w = round(720 * 432 / 514)
    cx0 = (1280 - crop_w) // 2
    panel = extra_bg.crop((cx0, 0, cx0 + crop_w, 720)).resize((432, 514), Image.Resampling.LANCZOS)
    panel = Image.alpha_composite(panel, Image.new("RGBA", (432, 514), (255, 250, 253, 155))).convert("RGB")
    p_pb = UI_DIR / "panel-bg.jpg"
    panel.save(p_pb, format="JPEG", quality=78, optimize=True, progressive=False)
    created["panel-bg.jpg"] = p_pb.stat().st_size

    # 3. Dialogue box background (432x271) derived from original CN pc/ja/mw/mw.png
    mw_sheet = open_vfs_img(vfs, r"pc\ja\mw\mw.png")  # 1280x440
    # Top 176px is the main dialogue window frame; stretch cleanly to 432x271 with soft warm-white interior
    mw_box = mw_sheet.crop((0, 0, 1280, 176)).resize((432, 271), Image.Resampling.LANCZOS)
    dlg_canvas = Image.new("RGBA", (432, 271), (250, 246, 250, 246))
    dlg_canvas.alpha_composite(mw_box)
    # Rounded box encloses ONLY text rows (30..192), keeping bottom zone clear for enlarged toolbar buttons
    d_draw = ImageDraw.Draw(dlg_canvas, "RGBA")
    d_draw.rounded_rectangle((28, 30, 404, 192), radius=10, fill=(255, 255, 255, 224), outline=(232, 165, 192, 225), width=2)
    p_db = UI_DIR / "dialogue-bg.png"
    dlg_canvas.quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(
        p_db, format="PNG", optimize=True, compress_level=9
    )
    created["dialogue-bg.png"] = p_db.stat().st_size

    # 4. Choice bars (360x48) derived from original CN pc/ja/mw/select.png (560x148 -> normal row 0, active row 1)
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

    # 5. Slice original CN title button icons from pc/ja/title/btn.png (480x288, col 1 is active magenta-red)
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
            "g.hiy": "和泉妃爱线通关标记（妃愛-ep.ast eval: g.hiy=1）",
            "g.kan": "常磐华乃线通关标记（華乃-ep.ast eval: g.kan=1）",
            "g.asu": "锦亚澄线通关标记（あすみ-ep.ast eval: g.asu=1）",
            "g.shi": "镰仓诗樱线通关标记（詩桜-ep_02.ast eval: g.shi=1）",
            "gscr.clearflag": "f1==1 or f2==1 or f3==1 or f4==1（解锁标题 EXTRA 按钮）",
            "gscr.allclear": "f1==1 and f2==1 and f3==1 and f4==1（全通标记）",
        },
        "titleBgm": "sound\\bgm\\bgm99.ogg (title_bgm={\"bgm99\",\"bgm99\"})",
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

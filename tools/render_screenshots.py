"""Render Stop 2 Watch 5 verification screenshots (3+ title states, 2-layer sprite scenes, event CG, OP frame)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(r"e:\Antigravity\hamidashi-rw5")
SRC = ROOT / "src"
STORY = SRC / "common/story"
SHOTS = ROOT / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
FONT_PATH = str(SRC / "common/hamidashi-text.otf")


def load_font(sz: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_PATH, sz)


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def render_title(bg_info: dict, _counter_txt: str = "") -> Image.Image:
    canvas = Image.new("RGBA", (432, 514), (255, 248, 251, 255))
    with Image.open(SRC / bg_info["src"].lstrip("/")) as top:
        canvas.paste(top.convert("RGBA"), (0, 0))
    with Image.open(SRC / "common/ui/title-lower-bg.jpg") as bot:
        canvas.paste(bot.convert("RGBA"), (0, 243))

    draw = ImageDraw.Draw(canvas, "RGBA")
    acc = hex_to_rgb(bg_info["accentColor"])
    tint = hex_to_rgb(bg_info["buttonTint"])

    btn_files = [
        "common/ui/btn/start.png",
        "common/ui/btn/cont.png",
        "common/ui/btn/extra.png",
        "common/ui/btn/config.png",
    ]
    for idx, rel in enumerate(btn_files):
        col = idx % 2
        row = idx // 2
        x0 = 32 + col * 192
        y0 = 264 + row * 114
        draw.rounded_rectangle((x0, y0, x0 + 176, y0 + 98), radius=14, fill=tint + (245,), outline=acc + (255,), width=2)
        with Image.open(SRC / rel) as bim:
            bi = bim.convert("RGBA")
            canvas.alpha_composite(bi, (x0 + (176 - bi.width) // 2, y0 + (98 - bi.height) // 2))

    return canvas.convert("RGB")


def render_play(bg_rel: str, sprites: list, speaker: str, text: str, chapter: str = "") -> Image.Image:
    canvas = Image.new("RGBA", (432, 514), (255, 248, 251, 255))
    stage = Image.new("RGBA", (432, 243), (0, 0, 0, 255))
    with Image.open(SRC / bg_rel.lstrip("/")) as bg_im:
        bg_fit = bg_im.convert("RGBA")
        bg_fit.thumbnail((432, 243), Image.Resampling.LANCZOS)
        stage.paste(bg_fit, ((432 - bg_fit.width) // 2, (243 - bg_fit.height) // 2))

    for sp in sprites:
        # [bodySrc, bw, bh, bl, bt, slot, opacity, faceSrc?, fw?, fh?, fl?, ft?]
        with Image.open(SRC / sp[0].lstrip("/")) as bim:
            b_rs = bim.convert("RGBA").resize((sp[1], sp[2]), Image.Resampling.LANCZOS)
            dx, dy = int(sp[3]), int(sp[4])
            sx0, sy0 = max(0, -dx), max(0, -dy)
            if sx0 < b_rs.width and sy0 < b_rs.height:
                stage.alpha_composite(b_rs, (max(0, dx), max(0, dy)), (sx0, sy0, b_rs.width, b_rs.height))
        if len(sp) >= 12 and sp[7]:
            with Image.open(SRC / sp[7].lstrip("/")) as fim:
                f_rs = fim.convert("RGBA").resize((sp[8], sp[9]), Image.Resampling.LANCZOS)
                fx, fy = int(sp[10]), int(sp[11])
                sx0, sy0 = max(0, -fx), max(0, -fy)
                if sx0 < f_rs.width and sy0 < f_rs.height:
                    stage.alpha_composite(f_rs, (max(0, fx), max(0, fy)), (sx0, sy0, f_rs.width, f_rs.height))

    canvas.paste(stage, (0, 0))
    with Image.open(SRC / "common/ui/dialogue-bg.png") as dlg:
        canvas.alpha_composite(dlg.convert("RGBA"), (0, 243))

    draw = ImageDraw.Draw(canvas)
    f_sp = load_font(18)
    f_ch = load_font(12)
    f_tx = load_font(24)
    f_tool = load_font(18)

    if speaker:
        draw.text((38, 248), speaker, font=f_sp, fill=(201, 61, 108, 255))

    no_start = set("。，、！？：；」』”）…—·～.,!?:;)")
    no_end = set("「『（“")
    def _is_word_ch(c: str) -> bool:
        return ("a" <= c <= "z") or ("A" <= c <= "Z") or ("0" <= c <= "9") or ("\uff21" <= c <= "\uff3a") or ("\uff41" <= c <= "\uff5a") or ("\uff10" <= c <= "\uff19")

    lines = []
    for para in text.split("\n"):
        cur = ""
        for ch in para:
            w_next = draw.textlength(cur + ch, font=f_tx)
            if cur and w_next > 338:
                if _is_word_ch(ch) and _is_word_ch(cur[-1]):
                    tail = len(cur)
                    while tail > 0 and _is_word_ch(cur[tail - 1]):
                        tail -= 1
                    if 0 < len(cur) - tail <= 10 and tail > 0:
                        lines.append(cur[:tail])
                        cur = cur[tail:] + ch
                        continue
                if (ch in no_start or cur[-1] in no_end) and len(cur) > 1:
                    lines.append(cur[:-1])
                    cur = cur[-1] + ch
                else:
                    lines.append(cur)
                    cur = ch
            else:
                cur += ch
        lines.append(cur)
    for i, ln in enumerate(lines[:4]):
        y = 282 + i * 38
        draw.text((38, y), ln, font=f_tx, fill=(43, 34, 40, 255))
        draw.line((38, y + 34, 394, y + 34), fill=(241, 220, 230, 255), width=1)

    for x, w, lbl in ((42, 108, "上一句"), (162, 108, "菜单"), (282, 108, "下一句")):
        draw.rounded_rectangle((x, 444, x + w, 486), radius=12, fill=(255, 255, 255, 255), outline=(234, 138, 169, 255), width=2)
        tw = draw.textlength(lbl, font=f_tool)
        draw.text((x + (w - tw) / 2, 455), lbl, font=f_tool, fill=(201, 61, 108, 255))

    return canvas.convert("RGB")


def render_op_frame(kf_rel: str) -> Image.Image:
    canvas = Image.new("RGB", (432, 514), (0, 0, 0))
    with Image.open(SRC / kf_rel.lstrip("/")) as kf:
        canvas.paste(kf.convert("RGB"), (0, 135))
    draw = ImageDraw.Draw(canvas)
    f15 = load_font(15)
    lbl = "点击跳过 OP"
    tw = draw.textlength(lbl, font=f15)
    draw.text(((432 - tw) / 2, 402), lbl, font=f15, fill=(255, 191, 213))
    return canvas


def find_samples():
    samples = {}
    for p in sorted(STORY.rglob("*.txt")):
        frames = json.loads(p.read_text("utf-8"))
        cur_bg = ""
        cur_sp = []
        for fr in frames:
            if "b" in fr:
                cur_bg = fr["b"]
            if "p" in fr:
                cur_sp = fr["p"]
            if "single" not in samples and len(cur_sp) == 1 and "/images/bg/" in cur_bg and fr.get("s") and len(fr.get("t", "")) > 8:
                samples["single"] = (cur_bg, cur_sp, fr.get("s", ""), fr["t"], fr.get("c", ""))
            if "multi" not in samples and len(cur_sp) >= 2 and "/images/bg/" in cur_bg and len(fr.get("t", "")) > 6:
                samples["multi"] = (cur_bg, cur_sp, fr.get("s", ""), fr["t"], fr.get("c", ""))
            if "eventcg" not in samples and "/images/ev/" in cur_bg and len(cur_sp) == 0 and len(fr.get("t", "")) > 8:
                samples["eventcg"] = (cur_bg, cur_sp, fr.get("s", ""), fr["t"], fr.get("c", ""))
        if len(samples) == 3:
            break
    return samples


def main():
    for old_shot in SHOTS.glob("title-unlocked-*.png"):
        old_shot.unlink()
    title_rep = json.loads((ROOT / "reports/title.json").read_text("utf-8"))
    bgs = {b["id"]: b for b in title_rep["backgrounds"]}

    render_title(bgs["default"], "").save(SHOTS / "title-default.png")

    samples = find_samples()
    render_play(*samples["single"]).save(SHOTS / "play-single-sprite.png")
    render_play(*samples["multi"]).save(SHOTS / "play-multi-sprite.png")
    render_play(*samples["eventcg"]).save(SHOTS / "play-event-cg.png")

    timeline = json.loads((ROOT / "converted/opening/timeline.json").read_text("utf-8"))
    mid_kf = timeline["frames"][len(timeline["frames"]) // 3]["src"]
    render_op_frame(mid_kf).save(SHOTS / "op-frame.png")

    print("RENDER_SCREENSHOTS_OK", [p.name for p in sorted(SHOTS.glob("*.png"))])


if __name__ == "__main__":
    main()

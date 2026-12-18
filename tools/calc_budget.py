"""Calculate full Watch 5 package byte & ZIP entry budget against 25,000,000 B / 4,100 entry caps."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pfs_vfs import PROJECT_ROOT

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SRC_COMMON = PROJECT_ROOT / "src/common"
REPORTS = PROJECT_ROOT / "reports"
STOP1 = REPORTS / "stop1"

CAP_BYTES = 25_000_000
ENTRY_CAP = 4_100


def dir_stats(p: Path) -> tuple[int, int]:
    if not p.exists():
        return 0, 0
    files = [f for f in p.rglob("*") if f.is_file()]
    return len(files), sum(f.stat().st_size for f in files)


def main():
    bg_cnt, bg_b = dir_stats(SRC_COMMON / "images/bg")
    ev_cnt, ev_b = dir_stats(SRC_COMMON / "images/ev")
    sd_cnt, sd_b = dir_stats(SRC_COMMON / "images/sd")
    cg_cnt, cg_b = dir_stats(SRC_COMMON / "images/cg")
    spb_cnt, spb_b = dir_stats(SRC_COMMON / "images/sp/b")
    spf_cnt, spf_b = dir_stats(SRC_COMMON / "images/sp/f")
    special_cnt = sum(1 for n in ("bg_black.jpg", "bg_white.jpg") if (SRC_COMMON / "images" / n).exists())
    special_b = sum((SRC_COMMON / "images" / n).stat().st_size for n in ("bg_black.jpg", "bg_white.jpg") if (SRC_COMMON / "images" / n).exists())

    ui_cnt, ui_b = dir_stats(SRC_COMMON / "ui")
    if (SRC_COMMON / "logo.png").exists():
        ui_cnt += 1
        ui_b += (SRC_COMMON / "logo.png").stat().st_size

    story_cnt, story_b = dir_stats(SRC_COMMON / "story")
    for fn in ("graph.js", "gallery.txt"):
        p = SRC_COMMON / fn
        if p.exists():
            story_cnt += 1
            story_b += p.stat().st_size

    font_p = SRC_COMMON / "hamidashi-text.otf"
    font_cnt, font_b = (1, font_p.stat().st_size) if font_p.exists() else (0, 0)

    tbgm_p = SRC_COMMON / "title-bgm.opus"
    tbgm_cnt, tbgm_b = (1, tbgm_p.stat().st_size) if tbgm_p.exists() else (0, 0)

    op_cnt, op_b = dir_stats(SRC_COMMON / "opening")
    for fn in ("opening.js", "opening-bgm.opus"):
        p = SRC_COMMON / fn
        if p.exists():
            op_cnt += 1
            op_b += p.stat().st_size

    # Story chunks & graph/text compress strongly (~35% of raw in ZIP DEFLATE), media stays ~100%
    zip_overhead_est = 320_000
    compressed_story_est = round(story_b * 0.40)
    est_zip_total = (
        bg_b + ev_b + sd_b + cg_b + special_b + spb_b + spf_b + ui_b + compressed_story_est + font_b + tbgm_b + op_b + zip_overhead_est
    )
    raw_total = bg_b + ev_b + sd_b + cg_b + special_b + spb_b + spf_b + ui_b + story_b + font_b + tbgm_b + op_b + zip_overhead_est
    total_entries = bg_cnt + ev_cnt + sd_cnt + cg_cnt + special_cnt + spb_cnt + spf_cnt + ui_cnt + story_cnt + font_cnt + tbgm_cnt + op_cnt + 25

    rep = {
        "capBytes": CAP_BYTES,
        "entryCap": ENTRY_CAP,
        "breakdown": {
            "backgrounds": {"count": bg_cnt + special_cnt, "bytes": bg_b + special_b},
            "eventCGs": {"count": ev_cnt, "bytes": ev_b},
            "sdCGs": {"count": sd_cnt, "bytes": sd_b},
            "otherCGs": {"count": cg_cnt, "bytes": cg_b},
            "spriteBodies": {"count": spb_cnt, "bytes": spb_b},
            "spriteFaces": {"count": spf_cnt, "bytes": spf_b},
            "uiAssetsAndLogo": {"count": ui_cnt, "bytes": ui_b},
            "storyAndGraphRaw": {"count": story_cnt, "bytes": story_b, "estimatedZipBytes": compressed_story_est},
            "subsetFont": {"count": font_cnt, "bytes": font_b},
            "titleBgm_bgm99": {"count": tbgm_cnt, "bytes": tbgm_b},
            "openingVideoAndAudio": {"count": op_cnt, "bytes": op_b},
            "estimatedCodeAndZipOverhead": {"bytes": zip_overhead_est},
        },
        "estimatedRawTotalBytes": raw_total,
        "estimatedZipTotalBytes": est_zip_total,
        "estimatedEntries": total_entries,
        "withinByteCapEst": est_zip_total <= CAP_BYTES,
        "withinEntryCap": total_entries <= ENTRY_CAP,
        "degradeOrderIfExceeded": [
            "1. OP frames (6fps q56 -> q42 / 5fps)",
            "2. BG/EV/SD JPEG quality (q26 -> q22)",
            "3. Sprite palette quantization (256-color -> 128-color RGBA palette)",
        ],
    }
    (REPORTS / "budget.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), "utf-8")
    print("BUDGET_OK", json.dumps({
        "rawTotal": raw_total,
        "estZipTotal": est_zip_total,
        "entries": total_entries,
        "withinByteCapEst": rep["withinByteCapEst"],
        "withinEntryCap": rep["withinEntryCap"],
    }))


if __name__ == "__main__":
    main()

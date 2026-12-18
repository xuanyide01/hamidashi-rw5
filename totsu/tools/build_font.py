"""Build static subset OTF font for Totsu RW5 from bundled sourcehansans-medium.otf (desubroutinize=True, hinting=False)."""
from __future__ import annotations

import json
import sys

from fontTools import subset
from fontTools.ttLib import TTFont

from pfs_vfs import PROJECT_ROOT, MergedVFS

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FONT_TEMP = PROJECT_ROOT / "probe/sourcehansans-medium.otf"
OUT_FONT = PROJECT_ROOT / "src/common/hamidashi-text.otf"
STOP1_REP = PROJECT_ROOT / "reports/stop1"

OUT_FONT.parent.mkdir(parents=True, exist_ok=True)
STOP1_REP.mkdir(parents=True, exist_ok=True)


def collect_strings(val, chars: set[str]) -> None:
    if isinstance(val, str):
        chars.update(val)
    elif isinstance(val, list):
        for x in val:
            collect_strings(x, chars)
    elif isinstance(val, dict):
        for x in val.values():
            collect_strings(x, chars)


def main():
    vfs = MergedVFS(include_cn=True)
    if not FONT_TEMP.exists():
        FONT_TEMP.parent.mkdir(parents=True, exist_ok=True)
        FONT_TEMP.write_bytes(vfs.read_bytes(r"font\sourcehansans-medium.otf"))

    chars = set(chr(x) for x in range(32, 127))
    for fp in (PROJECT_ROOT / "converted/frames").glob("*.json"):
        collect_strings(json.loads(fp.read_text("utf-8")), chars)
    chars.update((PROJECT_ROOT / "converted/graph.json").read_text("utf-8"))
    chars.update((PROJECT_ROOT / "converted/gallery.json").read_text("utf-8"))
    title_rep = PROJECT_ROOT / "reports/title.json"
    if title_rep.exists():
        t_data = json.loads(title_rep.read_text("utf-8"))
        for bg in t_data.get("backgrounds", []):
            chars.update(bg.get("label", ""))
            chars.update(bg.get("unlockDesc", ""))

    ui_strings = (
        "常轨脱离Creative凸开始游戏继续游戏目录CG鉴赏CG与特典OP动画OP回放设置选择路线"
        "和泉天梨和泉妃爱常磐华乃锦亚澄镰仓诗樱广梦智宏里莉莉子天梨线妃爱线华乃线亚澄线诗樱线主线"
        "返回确认取消保存进度读取进度自动阅读自动速度文字速度字体大小标准大号舒适关闭开启"
        "已通关未解锁点击切换上一页下一页上一组下一组上一位下一位返回列表返回标题返回游戏下一章上一句下一句菜单"
        "快速存档第页共个栏位删除覆盖确认覆盖加载中阅读完毕背景音乐音量静音开关选择下一步暂时无法继续打开菜单"
        "自动中即时显示快速逐字标准逐字慢速逐字显示方式标题音乐记忆回想篇章目录系统设置"
        "0123456789·：，。！？…—“”‘’（）《》/<>"
    )
    chars.update(ui_strings)
    index_ux = PROJECT_ROOT / "src/pages/index/index.ux"
    if index_ux.exists():
        chars.update(index_ux.read_text("utf-8"))
    chars.discard("\ufeff")

    font = TTFont(FONT_TEMP)
    cmap = font.getBestCmap()
    missing = sorted(c for c in chars if not c.isspace() and ord(c) >= 32 and ord(c) not in cmap)
    assert not missing, f"Missing chars from sourcehansans-medium.otf: {missing}"
    coverage = {ord(c) for c in chars if ord(c) >= 32 and (not c.isspace() or c == " ") and ord(c) in cmap}

    options = subset.Options()
    options.layout_features = []
    options.drop_tables += ["BASE", "GSUB", "GPOS", "VORG", "vhea", "vmtx"]
    options.desubroutinize = True
    options.hinting = False

    subsetter = subset.Subsetter(options=options)
    subsetter.populate(unicodes=coverage)
    subsetter.subset(font)

    for name in font["name"].names:
        if name.nameID in (1, 3, 4, 6, 16):
            try:
                name.string = "HamidashiWatchText".encode(name.getEncoding(), errors="replace")
            except Exception:
                pass

    font.save(OUT_FONT)
    verify_tt = TTFont(OUT_FONT)
    verify_cmap = set(verify_tt.getBestCmap())
    assert coverage <= verify_cmap, f"Subset cmap mismatch: {coverage - verify_cmap}"

    subr_count = 0
    if "CFF " in verify_tt:
        cff = verify_tt["CFF "].cff
        top = cff.topDictIndex[0]
        subr_count = len(getattr(cff, "GlobalSubrs", []))
        if hasattr(top, "Private") and hasattr(top.Private, "Subrs"):
            subr_count += len(top.Private.Subrs)
        assert subr_count == 0, f"CFF still has {subr_count} subroutines!"

    report = {
        "font": "HamidashiWatchText",
        "source": "vfs:font/sourcehansans-medium.otf",
        "desubroutinize": True,
        "hinting": False,
        "cffSubroutineCount": subr_count,
        "codepoints": len(coverage),
        "glyphs": len(verify_tt.getGlyphOrder()),
        "missingChars": missing,
        "fontBytes": OUT_FONT.stat().st_size,
        "path": "/common/hamidashi-text.otf",
    }
    (STOP1_REP / "text-font.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf-8")
    print("BUILD_FONT_OK", json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()

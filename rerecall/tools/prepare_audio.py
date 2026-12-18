"""Extract ReRecall Title BGM (sound/bgm/bgm99.ogg -> 40k Opus) and OP audio (movie/d1e86u7ftq.dat -> 40k Opus)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from pfs_vfs import GAME_DIR, PROJECT_ROOT, MergedVFS

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FFMPEG = Path(r"D:\codex\2026-09-06\g\work\libs\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe")
TEMP_DIR = PROJECT_ROOT / "probe/audio_src"
DEST_DIR = PROJECT_ROOT / "src/common"
STOP1_REP = PROJECT_ROOT / "reports/stop1"

for d in (TEMP_DIR, DEST_DIR, STOP1_REP):
    d.mkdir(parents=True, exist_ok=True)


def probe_duration_ms(path: Path) -> int:
    res = subprocess.run([str(FFMPEG), "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        return 0
    return round((int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) * 1000)


def main():
    vfs = MergedVFS(include_cn=True)
    bgm99_ogg = TEMP_DIR / "bgm99.ogg"
    bgm99_ogg.write_bytes(vfs.read_bytes(r"sound\bgm\bgm99.ogg"))

    tracks = [
        {
            "id": "title-bgm",
            "title": "标题曲 (bgm99)",
            "archiveSource": "sound\\bgm\\bgm99.ogg",
            "src": bgm99_ogg,
            "dst": DEST_DIR / "title-bgm.opus",
            "bitrate": "40k",
        },
        {
            "id": "opening-bgm",
            "title": "莉莉子 OP 主题曲 (movie/d1e86u7ftq.dat)",
            "archiveSource": "movie/d1e86u7ftq.dat",
            "src": GAME_DIR / "movie/d1e86u7ftq.dat",
            "dst": DEST_DIR / "opening-bgm.opus",
            "bitrate": "40k",
        },
    ]

    report = []
    for tr in tracks:
        subprocess.run(
            [
                str(FFMPEG),
                "-y",
                "-i",
                str(tr["src"]),
                "-vn",
                "-c:a",
                "libopus",
                "-b:a",
                tr["bitrate"],
                "-vbr",
                "on",
                "-compression_level",
                "10",
                "-application",
                "audio",
                str(tr["dst"]),
            ],
            check=True,
            capture_output=True,
        )
        raw = tr["dst"].read_bytes()
        assert raw[:4] == b"OggS" and b"OpusHead" in raw[:64], f"Invalid Opus header in {tr['dst']}"
        dur_ms = probe_duration_ms(tr["dst"])
        report.append(
            {
                "id": tr["id"],
                "title": tr["title"],
                "archiveSource": tr["archiveSource"],
                "path": "/common/" + tr["dst"].name,
                "bitrate": tr["bitrate"],
                "durationMs": dur_ms,
                "sourceBytes": tr["src"].stat().st_size,
                "bytes": tr["dst"].stat().st_size,
            }
        )

    out = {"tracks": report, "totalBytes": sum(r["bytes"] for r in report)}
    (STOP1_REP / "audio.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), "utf-8")
    print("PREPARE_AUDIO_OK", json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()

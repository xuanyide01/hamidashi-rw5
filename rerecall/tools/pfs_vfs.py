"""Virtual File System for Hamidashi Creative ReRecall (PF8 volumes + CN patch .pfs.099)."""
from __future__ import annotations

import hashlib
import io
import struct
from pathlib import Path
from typing import Dict, List, Tuple

GAME_DIR = Path(r"I:\galgame\游戏本体\常轨脱离 Creative ReRecall\Hamidashi Creative ReRecall")
PROJECT_ROOT = Path(__file__).resolve().parents[1]

PF_VOLUMES: List[Tuple[str, Path]] = [
    ("base", GAME_DIR / "hamidashirerecall.pfs"),
    ("vol000", GAME_DIR / "hamidashirerecall.pfs.000"),
    ("vol020", GAME_DIR / "hamidashirerecall.pfs.020"),
]
CN_PATCH_PF = GAME_DIR / "hamidashirerecall.pfs.099"


def normalize_rel(rel: str) -> str:
    return rel.replace("/", "\\").lstrip("\\").lower()


def parse_pf(path: Path) -> Dict[str, dict]:
    """Parse a PF8 (XOR-obfuscated data) or PF6 (plain data) archive index."""
    with open(path, "rb") as f:
        magic = f.read(3)
        if magic not in (b"pf8", b"pf6"):
            raise ValueError(f"Unsupported archive magic {magic!r} in {path}")
        idx_sz = struct.unpack("<I", f.read(4))[0]
        idx_data = f.read(idx_sz)

    xor_key = hashlib.sha1(idx_data).digest() if magic == b"pf8" else None
    pos = 0
    count = struct.unpack_from("<I", idx_data, pos)[0]
    pos += 4
    entries: Dict[str, dict] = {}
    for _ in range(count):
        nlen = struct.unpack_from("<I", idx_data, pos)[0]
        pos += 4
        name = idx_data[pos : pos + nlen].decode("utf-8", errors="replace")
        pos += nlen
        pos += 4  # reserved zero
        offset, size = struct.unpack_from("<II", idx_data, pos)
        pos += 8
        entries[normalize_rel(name)] = {
            "name": name,
            "offset": offset,
            "size": size,
            "archive": path,
            "xor_key": xor_key,
        }
    return entries


class MergedVFS:
    """Merged read-only view across PF archives with optional CN patch priority."""

    def __init__(self, include_cn: bool = True):
        self.files: Dict[str, dict] = {}
        self.volume_counts: Dict[str, int] = {}
        for vol_id, vol_path in PF_VOLUMES:
            if not vol_path.exists():
                continue
            entries = parse_pf(vol_path)
            self.volume_counts[vol_id] = len(entries)
            self.files.update(entries)
        if include_cn and CN_PATCH_PF.exists():
            cn_entries = parse_pf(CN_PATCH_PF)
            self.volume_counts["cn099"] = len(cn_entries)
            self.files.update(cn_entries)

    def exists(self, rel: str) -> bool:
        return normalize_rel(rel) in self.files

    def read_bytes(self, rel: str) -> bytes:
        key = normalize_rel(rel)
        info = self.files[key]
        with open(info["archive"], "rb") as f:
            f.seek(info["offset"])
            data = f.read(info["size"])
        xkey = info["xor_key"]
        if xkey is not None:
            klen = len(xkey)
            b = bytearray(data)
            for i in range(len(b)):
                b[i] ^= xkey[i % klen]
            return bytes(b)
        return data

    def read_text(self, rel: str) -> str:
        return self.read_bytes(rel).decode("utf-8-sig", errors="replace")

    def open_bytes_io(self, rel: str) -> io.BytesIO:
        return io.BytesIO(self.read_bytes(rel))

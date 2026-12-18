"""Virtual File System for Hamidashi Creative (PF8 volumes + EVB-wrapped PF6 CN patch)."""
from __future__ import annotations

import hashlib
import io
import struct
from pathlib import Path
from typing import Dict, List, Optional, Tuple

GAME_DIR = Path(r"I:\galgame\游戏本体\常轨脱离Creative\ハミダシクリエイティブ")
PROJECT_ROOT = Path(r"e:\Antigravity\hamidashi-rw5")
CN_PF6_CACHE = PROJECT_ROOT / "probe/hamidashi.pfs.099"
CN_PF6_EXPECTED_SIZE = 40_744_476

PF_VOLUMES: List[Tuple[str, Path]] = [
    ("base", GAME_DIR / "hamidashi.pfs"),
    ("vol000", GAME_DIR / "hamidashi.pfs.000"),
    ("vol001", GAME_DIR / "hamidashi.pfs.001"),
    ("vol002", GAME_DIR / "hamidashi.pfs.002"),
    ("vol003", GAME_DIR / "hamidashi.pfs.003"),
    ("vol010", GAME_DIR / "补丁/原版备份/hamidashi.pfs.010"),
]


def aplib_decompress(src: bytes) -> bytes:
    """Decompress a single aPLib-compressed block (used by Enigma Virtual Box EVB)."""
    out = bytearray()
    pos = 0
    tag = 0
    bitcount = 0
    n = len(src)

    def getbit() -> int:
        nonlocal tag, bitcount, pos
        bitcount -= 1
        if bitcount < 0:
            tag = src[pos]
            pos += 1
            bitcount = 7
        bit = (tag >> 7) & 1
        tag = (tag << 1) & 0xFF
        return bit

    def getgamma() -> int:
        res = 1
        while True:
            res = (res << 1) + getbit()
            if not getbit():
                break
        return res

    out.append(src[pos])
    pos += 1
    r0 = 0
    lwm = 0
    while pos < n:
        if getbit():
            if getbit():
                if getbit():
                    offs = 0
                    for _ in range(4):
                        offs = (offs << 1) + getbit()
                    out.append(out[-offs] if offs else 0)
                    lwm = 0
                else:
                    offs = src[pos]
                    pos += 1
                    length = 2 + (offs & 1)
                    offs >>= 1
                    if offs == 0:
                        break
                    for _ in range(length):
                        out.append(out[-offs])
                    r0 = offs
                    lwm = 1
            else:
                offs = getgamma()
                if lwm == 0 and offs == 2:
                    offs = r0
                    length = getgamma()
                    for _ in range(length):
                        out.append(out[-offs])
                else:
                    offs = offs - 3 if lwm == 0 else offs - 2
                    offs = (offs << 8) + src[pos]
                    pos += 1
                    length = getgamma()
                    if offs >= 32000:
                        length += 1
                    if offs >= 1280:
                        length += 1
                    if offs < 128:
                        length += 2
                    for _ in range(length):
                        out.append(out[-offs])
                    r0 = offs
                lwm = 1
        else:
            out.append(src[pos])
            pos += 1
            lwm = 0
    return bytes(out)


def ensure_cn_pf6(force: bool = False) -> Path:
    """Extract hamidashi.pfs.099 (PF6) from EVB-wrapped hamidashi_cn.pfs into probe/ cache."""
    if not force and CN_PF6_CACHE.exists() and CN_PF6_CACHE.stat().st_size == CN_PF6_EXPECTED_SIZE:
        with open(CN_PF6_CACHE, "rb") as f:
            if f.read(3) == b"pf6":
                return CN_PF6_CACHE

    evb_path = GAME_DIR / "hamidashi_cn.pfs"
    data = evb_path.read_bytes()
    if data[:4] != b"EVB\x00":
        raise ValueError(f"Expected EVB header in {evb_path}, got {data[:4]!r}")

    orig_size = struct.unpack_from("<I", data, 0xD2)[0]
    base_off = 0x109
    first_rel = struct.unpack_from("<Q", data, base_off)[0]
    if first_rel % 12 != 0:
        raise ValueError(f"Unexpected EVB chunk table alignment: {first_rel}")
    num_chunks = first_rel // 12

    chunks: List[bytes] = []
    for i in range(num_chunks):
        rel_off, csz = struct.unpack_from("<QI", data, base_off + i * 12)
        raw = data[base_off + rel_off : base_off + rel_off + csz]
        expected = min(65536, orig_size - i * 65536)
        chunks.append(raw if csz == expected else aplib_decompress(raw))

    full = b"".join(chunks)
    if len(full) != orig_size or full[:3] != b"pf6":
        raise ValueError(f"EVB extraction mismatch: len={len(full)}/{orig_size}, magic={full[:3]!r}")

    CN_PF6_CACHE.parent.mkdir(parents=True, exist_ok=True)
    CN_PF6_CACHE.write_bytes(full)
    return CN_PF6_CACHE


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
        name = idx_data[pos : pos + nlen].decode("utf-8", "replace").replace("/", "\\")
        pos += nlen
        unk, offset, size = struct.unpack_from("<III", idx_data, pos)
        pos += 12
        entries[name.lower()] = {
            "name": name,
            "archive": path,
            "magic": magic.decode("ascii"),
            "offset": offset,
            "size": size,
            "xor_key": xor_key,
        }
    return entries


class MergedVFS:
    """Merged virtual filesystem where later volumes override earlier ones."""

    def __init__(self, include_cn: bool = True):
        self.files: Dict[str, dict] = {}
        self.volumes: List[dict] = []
        cn_pf6 = ensure_cn_pf6() if include_cn else None

        mount_list: List[Tuple[str, Path]] = list(PF_VOLUMES)
        if cn_pf6 is not None:
            mount_list.append(("cn099", cn_pf6))

        for vol_id, vpath in mount_list:
            parsed = parse_pf(vpath)
            overridden = sum(1 for k in parsed if k in self.files)
            for k, entry in parsed.items():
                entry["volume"] = vol_id
                self.files[k] = entry
            self.volumes.append(
                {
                    "id": vol_id,
                    "path": str(vpath),
                    "bytes": vpath.stat().st_size,
                    "entries": len(parsed),
                    "overrodePrevious": overridden,
                }
            )

    def exists(self, rel: str) -> bool:
        return normalize_rel(rel) in self.files

    def info(self, rel: str) -> Optional[dict]:
        return self.files.get(normalize_rel(rel))

    def list_prefix(self, prefix: str) -> List[str]:
        p = normalize_rel(prefix)
        return sorted(k for k in self.files if k.startswith(p))

    def read_bytes(self, rel: str) -> bytes:
        entry = self.files[normalize_rel(rel)]
        with open(entry["archive"], "rb") as f:
            f.seek(entry["offset"])
            raw = f.read(entry["size"])
        xor_key = entry["xor_key"]
        if xor_key:
            klen = len(xor_key)
            # Fast bytewise XOR using int/bytes chunks where possible
            b_arr = bytearray(raw)
            for i in range(len(b_arr)):
                b_arr[i] ^= xor_key[i % klen]
            return bytes(b_arr)
        return raw

    def read_text(self, rel: str, encoding: str = "utf-8") -> str:
        return self.read_bytes(rel).decode(encoding, errors="replace")

    def open_bytes_io(self, rel: str) -> io.BytesIO:
        return io.BytesIO(self.read_bytes(rel))

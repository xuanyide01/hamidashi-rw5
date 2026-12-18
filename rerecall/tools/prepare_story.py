"""Compile all Hamidashi Creative ReRecall astver=2.0 scripts & tables into Watch 5 graph, frames, gallery & image map."""
from __future__ import annotations

import io
import json
import re
import sys
from collections import OrderedDict, deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

from lua_ast import parse_lua_table
from pfs_vfs import PROJECT_ROOT, MergedVFS

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CONV_DIR = PROJECT_ROOT / "converted"
FRAMES_DIR = CONV_DIR / "frames"
REPORTS_DIR = PROJECT_ROOT / "reports"
STOP1_DIR = REPORTS_DIR / "stop1"
PROBE_DIR = PROJECT_ROOT / "probe"

for d in (CONV_DIR, FRAMES_DIR, STOP1_DIR, PROBE_DIR):
    d.mkdir(parents=True, exist_ok=True)

STAGE_W = 1280
STAGE_H = 720
WATCH_W = 432
WATCH_H = 243
SCALE = WATCH_W / STAGE_W  # 0.3375

SPEAKER_MAP = {
    "智宏": "智宏",
    "智宏２": "智宏",
    "莉々子": "莉莉子",
    "莉莉々子": "莉莉子",
    "莉々子の母": "莉莉子的母亲",
    "莉々子の父": "莉莉子的父亲",
    "妃愛": "妃爱",
    "華乃": "华乃",
    "あすみ": "亚澄",
    "詩桜": "诗樱",
    "広夢": "广梦",
    "里": "里",
    "天梨": "天梨",
    "資正": "资正",
    "礼良": "礼良",
    "雪景シキ": "雪景四季",
    "妃愛のマネージャー": "妃爱的经纪人",
    "おじいちゃん": "爷爷",
    "おばあちゃん": "奶奶",
    "リーダー": "领队",
    "他校の女子生徒Ａ": "外校女学生A",
    "他校の女子生徒Ｂ": "外校女学生B",
    "他校の女子生徒Ｃ": "外校女学生C",
    "女子生徒Ａ": "女学生A",
    "女子生徒Ｂ": "女学生B",
    "女将": "老板娘",
    "温泉組合長": "温泉组合长",
    "漁協組合長": "渔协组合长",
    "農協組合長": "农协组合长",
    "理事長": "理事长",
    "\u3000": "",
}

FONT_SAFE_TRANS = str.maketrans({
    "―": "—",
    "♪": "～",
    "・": "·",
    "ー": "—",
    "円": "元",
    "呣": "唔",
    "嘙": "噗",
    "囉": "啰",
    "場": "场",
    "夢": "梦",
    "姫": "姬",
    "復": "复",
    "愔": "谙",
    "愛": "爱",
    "晩": "晚",
    "標": "标",
    "毘": "毗",
    "沒": "没",
    "産": "产",
    "確": "确",
    "磯": "矶",
    "華": "华",
    "覺": "觉",
    "詩": "诗",
    "錦": "锦",
    "階": "阶",
    "‹": "<",
    "›": ">",
})


def norm_text(s: str) -> str:
    return s.translate(FONT_SAFE_TRANS) if s else ""


def strip_dialogue_brackets(text: str, speaker: str) -> str:
    """Remove outer corner brackets 「」 from character-spoken lines while preserving 『』 & narration."""
    if not text or not speaker or speaker == "制作人员名单":
        return text
    t = text.strip()
    if t.startswith("「") and t.endswith("」"):
        depth = 0
        closed_early = False
        for idx, ch in enumerate(t):
            if ch == "「":
                depth += 1
            elif ch == "」":
                depth -= 1
                if depth == 0 and idx < len(t) - 1:
                    closed_early = True
                    break
        if not closed_early:
            return t[1:-1]
    m_note = re.match(r"^「([^」]*)」(\s*(?:（|\(|注|//).*)$", t)
    if m_note:
        return m_note.group(1) + m_note.group(2)
    if t.startswith("「") and "」" not in t:
        t = t[1:]
    if t.endswith("」") and "「" not in t:
        t = t[:-1]
    return t


def norm_speaker(raw_name: str, ja_override: str = "") -> str:
    sp = ja_override if ja_override else raw_name
    if not sp:
        return ""
    return norm_text(SPEAKER_MAP.get(sp, sp))


def flatten_text(ja_tbl: Any) -> str:
    if not ja_tbl:
        return ""
    if isinstance(ja_tbl, str):
        return ja_tbl
    parts: list[str] = []
    IGNORED_INLINE_TAGS = {"exfont", "bg", "fg", "fgact", "quake", "se", "vo", "lvo", "rt"}

    def walk(node: Any) -> None:
        if isinstance(node, str):
            parts.append(node)
        elif isinstance(node, list):
            if node and isinstance(node[0], str):
                tag = node[0]
                if tag == "rt2":
                    parts.append("\n")
                    return
                if tag in IGNORED_INLINE_TAGS:
                    return
            for x in node:
                walk(x)
        elif isinstance(node, dict):
            cmd = node.get(1)
            if cmd == "rt2":
                parts.append("\n")
            elif cmd == "ruby":
                t = node.get("text", "")
                if isinstance(t, str):
                    parts.append(t)
            elif isinstance(cmd, str) and cmd in IGNORED_INLINE_TAGS:
                return
            else:
                for k in sorted(x for x in node if isinstance(x, int)):
                    walk(node[k])

    walk(ja_tbl)
    return norm_text("".join(parts).strip("\r\n"))


def safe_int(val: Any, default: int = 0) -> int:
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return round(val)
    try:
        return round(float(str(val).strip()))
    except (ValueError, TypeError):
        return default


def normalize_flag_name(raw: str) -> str:
    return raw.strip().replace(".", "_")


def parse_eval_exp(exp: str) -> Optional[Tuple[str, Any]]:
    exp = exp.strip()
    m_inc = re.match(r"^([A-Za-z0-9_.]+)\s*=\s*\1\s*\+\s*(\d+)$", exp)
    if m_inc:
        return (normalize_flag_name(m_inc.group(1)), f"+{m_inc.group(2)}")
    m_set = re.match(r"^([A-Za-z0-9_.]+)\s*=\s*(\d+)$", exp)
    if m_set:
        return (normalize_flag_name(m_set.group(1)), int(m_set.group(2)))
    return None


def normalize_cond(cond: Optional[str]) -> Optional[List[Any]]:
    if not cond:
        return None
    expr = re.sub(r"\b([fg])\.([A-Za-z0-9_]+)", r"\1_\2", cond.strip())
    return [expr, 0]


def get_sorted_blocks(ast: dict) -> List[Tuple[int, str, dict]]:
    out = []
    for k, v in ast.items():
        if isinstance(k, str) and isinstance(v, dict):
            m = re.match(r"^block_(\d+)$", k)
            if m:
                out.append((int(m.group(1)), k, v))
    out.sort(key=lambda x: x[0])
    return out


class AssetRegistry:
    def __init__(self, vfs: MergedVFS):
        self.vfs = vfs
        self.bg_assets: Dict[str, dict] = OrderedDict()
        self.bg_size_cache: Dict[str, Tuple[int, int]] = {}
        self.fg_bodies: Dict[str, dict] = OrderedDict()
        self.fg_faces: Dict[str, dict] = OrderedDict()
        self.png_comment_cache: Dict[str, Tuple[int, int, int, int, Optional[int]]] = {}
        self.unresolved: List[dict] = []
        self.body_y_offsets: Dict[str, set[int]] = {}
        self.sprite_table: Dict[str, dict] = OrderedDict()

    def get_png_pos(self, vfs_rel: str) -> Tuple[int, int, int, int, Optional[int]]:
        k = vfs_rel.lower()
        if k in self.png_comment_cache:
            return self.png_comment_cache[k]
        raw = self.vfs.read_bytes(k)
        with Image.open(io.BytesIO(raw)) as im:
            w, h = im.size
            cmt = im.info.get("comment", "")
        bx, by, bw, bh, frames = 0, 0, w, h, None
        if isinstance(cmt, str) and cmt.startswith("pos,"):
            parts = cmt.split(",")
            bx = int(parts[1])
            by = int(parts[2])
            bw = int(parts[3])
            bh = int(parts[4])
            if len(parts) >= 6 and parts[5].isdigit():
                frames = int(parts[5])
        res = (bx, by, bw, bh, frames)
        self.png_comment_cache[k] = res
        return res

    def get_image_size(self, vfs_rel: str) -> Tuple[int, int]:
        k = vfs_rel.lower()
        if k not in self.bg_size_cache:
            raw = self.vfs.read_bytes(k)
            with Image.open(io.BytesIO(raw)) as im:
                self.bg_size_cache[k] = im.size
        return self.bg_size_cache[k]

    def resolve_bg(self, path_attr: str, file_attr: str, cmd_dict: Optional[dict] = None) -> Tuple[str, str]:
        f_low = file_attr.lower()
        p_low = path_attr.lower()
        if f_low == "black":
            return "/common/images/bg_black.jpg", "special:black"
        if f_low == "white":
            return "/common/images/bg_white.jpg", "special:white"

        candidates: List[Tuple[str, str]] = []
        crop_rect: Optional[List[int]] = None

        if ":ev/" in p_low or f_low.startswith(("ev_", "zev_")):
            cat = "ev"
            folder = p_low.replace(":ev/", "").strip("/")
            if not folder:
                base_n = f_low[1:] if f_low.startswith("zev_") else f_low
                folder = "_".join(base_n.split("_")[:3])
            if f_low.startswith("zev_") and self.vfs.exists(f"image\\ev\\{folder}\\{f_low}.png"):
                z_vfs = f"image\\ev\\{folder}\\{f_low}.png"
                w, h = self.get_image_size(z_vfs)
                px = safe_int((cmd_dict or {}).get("x"), 0)
                py = safe_int((cmd_dict or {}).get("y"), 0)
                zoom = safe_int((cmd_dict or {}).get("zoom"), 100)
                vis_w = max(1, min(w, round(STAGE_W * 100 / max(1, zoom))))
                vis_h = max(1, min(h, round(STAGE_H * 100 / max(1, zoom))))
                src_cx = (w / 2.0) - px
                src_cy = (h / 2.0) - py
                x0 = round(src_cx - vis_w / 2.0)
                y0 = round(src_cy - vis_h / 2.0)
                x0 = max(0, min(w - vis_w, x0))
                y0 = max(0, min(h - vis_h, y0))
                crop_rect = [x0, y0, x0 + vis_w, y0 + vis_h]
                norm = f_low[1:]
                z_tag = f"_z{zoom}" if zoom != 100 else ""
                watch_rel = f"/common/images/ev/z_{norm}_{px}_{py}{z_tag}.jpg"
                candidates.append((z_vfs, "ev"))
            else:
                norm = f_low[1:] if f_low.startswith("zev_") else f_low
                candidates.append((f"image\\ev\\{folder}\\{norm}.png", "ev"))
                candidates.append((f"image\\ev\\{folder}\\{f_low}.png", "ev"))
                watch_rel = f"/common/images/ev/{norm}.jpg"
        elif ":sd/" in p_low or f_low.startswith("sd_"):
            folder = p_low.replace(":sd/", "").strip("/") or "_".join(f_low.split("_")[:3])
            candidates.append((f"image\\sd\\{folder}\\{f_low}.png", "sd"))
            watch_rel = f"/common/images/sd/{f_low}.jpg"
            cat = "sd"
        elif ":cg/" in p_low:
            candidates.append((f"image\\cg\\{f_low}.png", "cg"))
            watch_rel = f"/common/images/cg/{f_low}.jpg"
            cat = "cg"
        else:
            norm = f_low[1:] if f_low.startswith("zbg") else f_low
            candidates.append((f"image\\bg\\{norm}.png", "bg"))
            candidates.append((f"image\\bg\\{f_low}.png", "bg"))
            watch_rel = f"/common/images/bg/{norm}.jpg"
            cat = "bg"

        chosen = None
        for vpath, _c in candidates:
            if self.vfs.exists(vpath):
                chosen = vpath
                break
        if chosen is None:
            self.unresolved.append({"kind": cat, "path": path_attr, "file": file_attr})
            return "/common/images/bg_black.jpg", f"missing:{file_attr}"

        if watch_rel not in self.bg_assets:
            entry = {
                "category": cat,
                "vfsPath": chosen,
                "watchPath": watch_rel,
            }
            if crop_rect is not None:
                entry["cropRect"] = crop_rect
            self.bg_assets[watch_rel] = entry
        return watch_rel, chosen

    def resolve_fg(self, cmd: dict) -> Optional[dict]:
        path_attr = str(cmd.get("path", "")).lower()
        file_attr = str(cmd.get("file", "")).lower()
        face_attr = str(cmd.get("face", "")).lower()
        if not path_attr or not file_attr:
            return None
        parts = [x for x in path_attr.split("/") if x]
        char_id = parts[1] if len(parts) >= 2 else "unk"
        size_id = parts[2] if len(parts) >= 3 else str(cmd.get("size", "no")).lower()

        body_vfs = f"image\\fg\\{char_id}\\{size_id}\\{file_attr}.png"
        if not self.vfs.exists(body_vfs):
            self.unresolved.append({"kind": "fg_body", "vfs": body_vfs, "cmd": cmd})
            return None

        bx, by, bw, bh, _ = self.get_png_pos(body_vfs)
        px_off = safe_int(cmd.get("x"), 0)
        py_off = safe_int(cmd.get("y"), 0)

        screen_top = by + py_off
        vis_y0 = max(0, 0 - screen_top)
        vis_y1 = min(bh, STAGE_H - screen_top)
        if vis_y1 <= vis_y0:
            vis_y0, vis_y1 = 0, min(bh, STAGE_H)
        crop_bh = vis_y1 - vis_y0
        eff_screen_top = screen_top + vis_y0

        default_y0 = max(0, 0 - by)
        default_y1 = min(bh, STAGE_H - by)
        suffix = "" if (vis_y0 == default_y0 and vis_y1 == default_y1) else f"_y{vis_y0}_{vis_y1}"
        body_watch = f"/common/images/sp/b/{char_id}/{file_attr}{suffix}.png"
        if body_watch not in self.fg_bodies:
            self.fg_bodies[body_watch] = {
                "char": char_id,
                "size": size_id,
                "file": file_attr,
                "vfsPath": body_vfs,
                "watchPath": body_watch,
                "origPos": [bx, by, bw, bh],
                "cropSrcY": [vis_y0, vis_y1],
            }
        self.body_y_offsets.setdefault(body_watch, set()).add(eff_screen_top)

        w_left = round((bx + px_off) * SCALE)
        w_top = round(eff_screen_top * SCALE)
        w_w = max(1, round(bw * SCALE))
        w_h = max(1, round(crop_bh * SCALE))

        face_info = None
        if face_attr:
            face_vfs_exact = f"image\\fg\\{char_id}\\{size_id}\\{face_attr}.png"
            if self.vfs.exists(face_vfs_exact):
                fx, fy, fw, fh, _frames = self.get_png_pos(face_vfs_exact)
                z1_cand = f"image\\fg\\{char_id}\\z1\\{face_attr}.png"
                src_face_vfs = z1_cand if self.vfs.exists(z1_cand) else face_vfs_exact
                _, _, sfw, sfh, sframes = self.get_png_pos(src_face_vfs)
                face_watch = f"/common/images/sp/f/{char_id}/{face_attr}.png"
                if face_watch not in self.fg_faces:
                    self.fg_faces[face_watch] = {
                        "char": char_id,
                        "face": face_attr,
                        "vfsPath": src_face_vfs,
                        "watchPath": face_watch,
                        "frameSize": [sfw, sfh],
                        "animFrames": sframes,
                    }
                fl = round((fx + px_off) * SCALE)
                ft = round((fy + py_off) * SCALE)
                fww = max(1, round(fw * SCALE))
                fhh = max(1, round(fh * SCALE))
                face_info = [face_watch, fww, fhh, fl, ft]
                self.sprite_table[f"{body_vfs}+{face_vfs_exact}@{px_off},{py_off}"] = {
                    "origBody": [bx, by, bw, bh],
                    "origFace": [fx, fy, fw, fh],
                    "tagOffset": [px_off, py_off],
                    "watchBody": [w_left, w_top, w_w, w_h],
                    "watchFace": [fl, ft, fww, fhh],
                }
            else:
                self.unresolved.append({"kind": "fg_face", "vfs": face_vfs_exact})

        return {
            "body": [body_watch, w_w, w_h, w_left, w_top],
            "face": face_info,
        }


def make_stem_slug(stem: str) -> str:
    s = stem.replace("莉々子hシーン", "rir_h").replace("莉々子-", "rir_").replace("莉々子", "rir_")
    return s


def parse_ast_blocks(ast: dict) -> Tuple[Dict[int, dict], Dict[str, int]]:
    """Map astver 2.0 string block keys (block_00000..) to sequential 0-based ints."""
    blocks_by_idx: Dict[int, dict] = {}
    block_name_to_idx: Dict[str, int] = {}
    for _, bname, bdict in get_sorted_blocks(ast):
        bidx = len(blocks_by_idx)
        block_name_to_idx[bname] = bidx
        blocks_by_idx[bidx] = bdict
    return blocks_by_idx, block_name_to_idx


def compile_story():
    vfs = MergedVFS(include_cn=True)
    reg = AssetRegistry(vfs)

    story_keys = sorted(
        k
        for k in vfs.files
        if k.startswith("script\\")
        and k.endswith(".ast")
        and not Path(k).name.startswith("scene")
        and k not in ("script\\brandlogo.ast", "script\\gamestart.ast", "script\\pack.ast")
    )
    print(f"Parsing {len(story_keys)} story AST files...")

    parsed_asts: Dict[str, dict] = {}
    ast_blocks: Dict[str, Dict[int, dict]] = {}
    ast_bmap: Dict[str, Dict[str, int]] = {}
    for k in story_keys:
        stem = Path(k).stem
        ast = parse_lua_table(vfs.read_text(k), strip_prefix="ast")
        parsed_asts[stem] = ast
        bdict, bmap = parse_ast_blocks(ast)
        ast_blocks[stem] = bdict
        ast_bmap[stem] = bmap

    # Start points (0-based block index, 1-based cmd index matching Lua table arrays)
    entry_points: Dict[str, set[Tuple[int, int]]] = {stem: {(0, 1)} for stem in parsed_asts}

    def resolve_label(tfile: str, tlabel: str) -> Tuple[int, int]:
        labels = parsed_asts[tfile].get("label") or {}
        linfo = labels.get(tlabel)
        if not linfo:
            raise KeyError(f"Missing label {tlabel} in {tfile}")
        bname = str(linfo["block"])
        bi = ast_bmap[tfile][bname]
        ci = int(linfo.get("label", 1))
        return (bi, ci)

    for stem, ast in parsed_asts.items():
        bdict = ast_blocks[stem]
        for bi in sorted(bdict):
            blk = bdict[bi]
            for ci in sorted(x for x in blk if isinstance(x, int)):
                cmd = blk[ci]
                if not isinstance(cmd, dict):
                    continue
                op = cmd.get(1)
                if op == "excall":
                    tfile = cmd.get("file", stem)
                    tlabel = cmd.get("label")
                    if tfile not in parsed_asts:
                        raise KeyError(f"Missing target AST {tfile} in {stem}")
                    if tlabel:
                        entry_points[tfile].add(resolve_label(tfile, tlabel))
                    else:
                        entry_points[tfile].add((0, 1))
                elif op == "select":
                    if "file" in cmd:
                        entry_points[cmd["file"]].add((0, 1))
                    elif "label" in cmd:
                        entry_points[stem].add(resolve_label(stem, cmd["label"]))

    lw_raw = vfs.read_text(r"system\table\list_windows.tbl")
    csv_idx = lw_raw.find("\ncsv=")
    if csv_idx < 0:
        csv_idx = lw_raw.find("csv=")
    list_win_csv = parse_lua_table(lw_raw[csv_idx:], strip_prefix="csv")

    memory_entries: List[dict] = []
    for sk, sv in (list_win_csv.get("extra_scene") or {}).items():
        vals = sv if isinstance(sv, list) else [sv[k] for k in sorted(x for x in sv if isinstance(x, int))] if isinstance(sv, dict) else []
        if len(vals) < 5:
            continue
        char_idx = int(vals[0])
        order_idx = int(vals[1])
        scene_ast_name = str(vals[2])
        scene_lbl = str(vals[3])
        thumb_cg = str(vals[4])
        s_ast = parse_lua_table(vfs.read_text(f"script\\{scene_ast_name}.ast"), strip_prefix="ast")
        sbdict, _ = parse_ast_blocks(s_ast)
        target_file = None
        target_label = None
        blk0 = sbdict.get(0, {})
        for ci in sorted(x for x in blk0 if isinstance(x, int)):
            c = blk0[ci]
            if isinstance(c, dict) and c.get(1) == "excall":
                target_file = c.get("file")
                target_label = c.get("label") or scene_lbl
                break
        if target_file and target_file in parsed_asts:
            ep = resolve_label(target_file, target_label) if (target_label and target_label in (parsed_asts[target_file].get("label") or {})) else (0, 1)
            entry_points[target_file].add(ep)
            memory_entries.append(
                {
                    "id": sk,
                    "charIdx": char_idx,
                    "order": order_idx,
                    "targetFile": target_file,
                    "targetPos": ep,
                    "thumbCg": thumb_cg,
                }
            )

    stem_slug = {stem: make_stem_slug(stem) for stem in sorted(parsed_asts)}
    node_id_map: Dict[Tuple[str, int, int], str] = {}
    used_ids: set[str] = set()

    def get_node_id(stem: str, bi: int, ci: int) -> str:
        key = (stem, bi, ci)
        if key in node_id_map:
            return node_id_map[key]
        base = stem_slug[stem]
        nid = base if (bi == 0 and ci == 1) else f"{base}_b{bi}_{ci}"
        if nid in used_ids:
            nid = f"{base}_b{bi}_{ci}_{len(used_ids)}"
        used_ids.add(nid)
        node_id_map[key] = nid
        return nid

    for stem, eps in sorted(entry_points.items()):
        for bi, ci in sorted(eps):
            get_node_id(stem, bi, ci)

    nodes: Dict[str, dict] = OrderedDict()
    ast_meta: Dict[str, dict] = {}
    segments_order: List[Tuple[str, Tuple[int, int]]] = []
    for stem in sorted(parsed_asts):
        bdict = ast_blocks[stem]
        all_pos: List[Tuple[int, int]] = []
        for bi in sorted(bdict):
            blk = bdict[bi]
            for ci in sorted(k for k in blk if isinstance(k, int)):
                all_pos.append((bi, ci))
        pos_to_linear = {p: idx for idx, p in enumerate(all_pos)}
        extra_starts: set[Tuple[int, int]] = set(entry_points[stem])
        for idx, (bi, ci) in enumerate(all_pos):
            cmd = bdict[bi][ci]
            op_chk = cmd[0] if isinstance(cmd, list) and cmd else (cmd.get(1) if isinstance(cmd, dict) else "")
            if isinstance(cmd, dict) and op_chk == "excall" and cmd.get("cond"):
                if idx + 1 < len(all_pos):
                    extra_starts.add(all_pos[idx + 1])
            elif op_chk == "sceneend":
                if idx + 1 < len(all_pos):
                    extra_starts.add(all_pos[idx + 1])
        sorted_starts = sorted(extra_starts, key=lambda p: pos_to_linear[p])
        ast_meta[stem] = {
            "blocks": bdict,
            "all_pos": all_pos,
            "pos_to_linear": pos_to_linear,
            "start_set": set(extra_starts),
            "default_chapter": f"莉莉子 {stem.replace('莉々子-', '').replace('莉々子hシーン', 'H')}",
        }
        for sp in sorted_starts:
            segments_order.append((stem, sp))

    DEFAULT_STATE = ("/common/images/bg_black.jpg", (), ())

    def clone_state(base_bg: str, overlays: Dict[int, dict], cur_sprites: OrderedDict) -> Tuple[str, tuple, tuple]:
        ov_tuple = tuple(sorted((int(k), v["src"], bool(v["hideFg"])) for k, v in overlays.items()))
        sp_tuple = tuple((k, json.dumps(v, ensure_ascii=False, sort_keys=True)) for k, v in cur_sprites.items())
        return (base_bg, ov_tuple, sp_tuple)

    def unpack_state(st: Tuple[str, tuple, tuple]) -> Tuple[str, Dict[int, dict], OrderedDict]:
        base_bg = st[0]
        overlays: Dict[int, dict] = {int(k): {"src": src, "hideFg": hfg} for k, src, hfg in st[1]}
        cur_sprites: OrderedDict = OrderedDict()
        for k, raw_v in st[2]:
            cur_sprites[k] = json.loads(raw_v)
        return base_bg, overlays, cur_sprites

    def effective_visual(base_bg: str, overlays: Dict[int, dict], cur_sprites: OrderedDict) -> Tuple[str, list]:
        active_bg = base_bg
        hide_fg = False
        if overlays:
            top_id = max(overlays.keys())
            active_bg = overlays[top_id]["src"]
            hide_fg = any(ov["hideFg"] for ov in overlays.values())
        sp_arr = []
        if not hide_fg:
            for sv in cur_sprites.values():
                b_arr = sv["body"]
                f_arr = sv["face"]
                row = [b_arr[0], b_arr[1], b_arr[2], b_arr[3], b_arr[4], norm_text(sv["slot"]), 1]
                if f_arr:
                    row.extend(f_arr)
                sp_arr.append(row)
        return active_bg, sp_arr

    def extract_block_dialogue(blk: dict) -> Tuple[str, str]:
        """Extract speaker and dialogue text from astver 2.0 blk['text']['ja']."""
        text_tbl = blk.get("text")
        if not isinstance(text_tbl, dict):
            return "", ""
        ja = text_tbl.get("ja")
        if not ja:
            return "", ""
        if isinstance(ja, dict):
            entries = [ja[k] for k in sorted(x for x in ja if isinstance(x, int))]
        elif isinstance(ja, list):
            entries = ja
        else:
            return "", flatten_text(ja)

        speaker = ""
        text_parts: List[str] = []
        for entry in entries:
            if isinstance(entry, dict):
                nm = entry.get("name")
                if not speaker and nm:
                    if isinstance(nm, dict):
                        raw_nm = str(nm.get(1) or nm.get("name") or nm.get("ja") or "")
                    elif isinstance(nm, list) and nm:
                        raw_nm = str(nm[0])
                    else:
                        raw_nm = str(nm)
                    speaker = norm_speaker(raw_nm)
                part = flatten_text(entry)
                if part:
                    text_parts.append(part)
            elif isinstance(entry, str):
                text_parts.append(norm_text(entry))
        full = "".join(text_parts).strip("\r\n")
        return speaker, strip_dialogue_brackets(full, speaker)

    def trace_segment(stem: str, sp: Tuple[int, int], init_state: Tuple[str, tuple, tuple], emit_frames: bool):
        m = ast_meta[stem]
        bdict = m["blocks"]
        all_pos = m["all_pos"]
        pos_to_linear = m["pos_to_linear"]
        start_set = m["start_set"]

        nid = get_node_id(stem, sp[0], sp[1])
        base_bg, overlays, cur_sprites = unpack_state(init_state)
        frames: List[dict] = []
        node_sets: List[List[Any]] = []
        node_ops: List[int] = []
        node_title = m["default_chapter"]
        node_choices: List[dict] = []
        node_next: List[dict] = []
        node_complete: List[str] = []
        out_edges: List[Tuple[str, Tuple[str, tuple, tuple]]] = []
        terminated = False
        pending_selects: List[dict] = []
        saw_title_end = False

        idx = pos_to_linear[sp]
        while idx < len(all_pos):
            bi, ci = all_pos[idx]
            if idx > pos_to_linear[sp] and (bi, ci) in start_set:
                next_nid = get_node_id(stem, bi, ci)
                node_next.append({"to": next_nid})
                out_edges.append((next_nid, clone_state(base_bg, overlays, cur_sprites)))
                terminated = True
                break

            blk = bdict[bi]
            cmd = blk[ci]
            if isinstance(cmd, list):
                op = cmd[0] if cmd else ""
                cmd_dict: dict = {1: op}
            elif isinstance(cmd, dict):
                op = cmd.get(1, "")
                cmd_dict = cmd
            else:
                idx += 1
                continue

            if op == "savetitle" and isinstance(cmd_dict.get("text"), str):
                node_title = norm_text(cmd_dict["text"])

            elif op == "bg":
                p_attr = str(cmd_dict.get("path", ""))
                f_attr = str(cmd_dict.get("file", ""))
                p_low = p_attr.lower()
                f_low = f_attr.lower()
                id_attr = cmd_dict.get("id")
                if ":sys/" in p_low or ":ani/" in p_low or ":line/" in p_low:
                    pass
                elif id_attr in (7, 9) and f_low in ("white", "black") and ":cg/" not in p_low:
                    pass
                else:
                    new_bg, _ = reg.resolve_bg(p_attr, f_attr, cmd_dict)
                    layer_no = int(id_attr) if id_attr is not None else 0
                    if layer_no <= 0:
                        base_bg = new_bg
                        overlays.clear()
                        cur_sprites.clear()
                    else:
                        is_full_overlay = (":sd/" in p_low) or (":cg/" in p_low and not f_low.startswith("cutin_"))
                        overlays[layer_no] = {"src": new_bg, "hideFg": is_full_overlay}

            elif op == "cgdel":
                cid = cmd_dict.get("id")
                cid_i = int(cid) if cid is not None else -1
                if cid_i == -1:
                    overlays.clear()
                else:
                    overlays.pop(cid_i, None)

            elif op == "fg":
                mode = int(cmd_dict.get("mode", 3) or 3)
                ch = str(cmd_dict.get("ch", "") or "")
                if mode == -2:
                    cur_sprites.clear()
                elif mode in (-1, 1):
                    if ch and ch in cur_sprites:
                        del cur_sprites[ch]
                elif mode >= 2:
                    fg_res = reg.resolve_fg(cmd_dict)
                    if fg_res:
                        slot_key = ch or str(cmd_dict.get("id", "0"))
                        art_id = str(cmd_dict.get("id", slot_key))
                        for existing_k, existing_v in list(cur_sprites.items()):
                            if existing_k != slot_key and existing_v["artId"] == art_id:
                                del cur_sprites[existing_k]
                        cur_sprites[slot_key] = {
                            "artId": art_id,
                            "slot": slot_key,
                            "body": fg_res["body"],
                            "face": fg_res["face"],
                        }

            elif op == "fgdel":
                ch = str(cmd_dict.get("ch", "") or "")
                if ch in cur_sprites:
                    del cur_sprites[ch]

            elif op in ("fgdelall", "ntclear"):
                cur_sprites.clear()

            elif op == "eval":
                parsed_ev = parse_eval_exp(str(cmd_dict.get("exp", "")))
                if parsed_ev:
                    k_ev, v_ev = parsed_ev
                    if k_ev == "g_end" and v_ev == 1:
                        node_complete.append("rirClear")
                    else:
                        node_sets.append([k_ev, v_ev])

            elif op == "movie":
                mfile = str(cmd_dict.get("file", ""))
                if mfile == "digest1":
                    node_ops.append(len(frames))
                    if emit_frames:
                        frames.append(
                            {
                                "b": "/common/images/bg_black.jpg",
                                "p": [],
                                "s": "",
                                "t": "【OP动画：常轨脱离 Creative ReRecall】",
                            }
                        )
                elif emit_frames:
                    frames.append(
                        {
                            "b": "/common/images/bg_black.jpg",
                            "p": [],
                            "s": "",
                            "t": "【回想短片 · 前情回顾】",
                        }
                    )

            elif op == "staffroll":
                ch_sr = norm_speaker(str(cmd_dict.get("ch", "")))
                if emit_frames:
                    frames.append(
                        {
                            "b": "/common/images/bg_black.jpg",
                            "p": [],
                            "s": "制作人员名单",
                            "t": f"—— {ch_sr}线 结局 Staff Roll ——",
                        }
                    )

            elif op == "text":
                sp_str, txt_str = extract_block_dialogue(blk)
                if txt_str and emit_frames:
                    active_bg, sp_arr = effective_visual(base_bg, overlays, cur_sprites)
                    frames.append(
                        {
                            "b": active_bg,
                            "p": sp_arr,
                            "s": sp_str,
                            "t": txt_str,
                            "c": node_title,
                        }
                    )

            elif op == "select":
                if cmd_dict.get("text") == "select":
                    pending_selects.append(cmd_dict)
                elif "name" in cmd_dict and pending_selects:
                    sel_ja = (blk.get("select") or {}).get("ja") or []
                    if isinstance(sel_ja, dict):
                        sel_texts = [sel_ja[k] for k in sorted(sel_ja) if isinstance(k, int)]
                    else:
                        sel_texts = list(sel_ja)
                    snap = clone_state(base_bg, overlays, cur_sprites)
                    for s_idx, sc in enumerate(pending_selects):
                        opt_text = sel_texts[s_idx] if s_idx < len(sel_texts) else f"选项 {s_idx + 1}"
                        if "file" in sc:
                            tgt_nid = get_node_id(sc["file"], 0, 1)
                        else:
                            pos = resolve_label(stem, sc["label"])
                            tgt_nid = get_node_id(stem, pos[0], pos[1])
                        eff = parse_eval_exp(str(sc.get("exp", ""))) if sc.get("exp") else None
                        ch_obj = {"text": norm_text(str(opt_text)), "to": tgt_nid}
                        if eff:
                            ch_obj["effect"] = [eff[0], eff[1]]
                        node_choices.append(ch_obj)
                        out_edges.append((tgt_nid, snap))
                    pending_selects = []
                    terminated = True
                    break

            elif op == "excall":
                tfile = cmd_dict.get("file", stem)
                tlabel = cmd_dict.get("label")
                if tlabel:
                    pos = resolve_label(tfile, tlabel)
                    tgt_nid = get_node_id(tfile, pos[0], pos[1])
                else:
                    tgt_nid = get_node_id(tfile, 0, 1)

                out_edges.append((tgt_nid, clone_state(base_bg, overlays, cur_sprites)))
                cond_raw = cmd_dict.get("cond")
                if cond_raw:
                    node_next.append({"when": normalize_cond(cond_raw), "to": tgt_nid})
                else:
                    node_next.append({"to": tgt_nid})
                    terminated = True
                    break

            elif op == "タイトル":
                saw_title_end = True
                node_next.append({"to": "@end"})
                terminated = True
                break

            elif op == "sceneend":
                if idx + 1 < len(all_pos):
                    nxt_bi, nxt_ci = all_pos[idx + 1]
                    nxt_nid = get_node_id(stem, nxt_bi, nxt_ci)
                    node_next.append({"when": ["is_scene==1", 0], "to": "@end"})
                    node_next.append({"to": nxt_nid})
                    out_edges.append((nxt_nid, clone_state(base_bg, overlays, cur_sprites)))
                else:
                    node_next.append({"to": "@end"})
                terminated = True
                break

            idx += 1

        if not terminated:
            node_next.append({"to": "@end"})

        node_meta = {
            "route": "龙闲莉莉子线",
            "chapter": m["default_chapter"],
            "title": node_title,
            "count": len(frames),
            "chunks": [],
            **({"sets": node_sets} if node_sets else {}),
            **({"ops": node_ops} if node_ops else {}),
            **({"complete": sorted(set(node_complete))} if node_complete else {}),
            **({"choices": node_choices} if node_choices else {"next": node_next}),
        }
        is_ending = any(e.get("to") == "@end" for e in node_next)
        if is_ending and not node_choices and saw_title_end:
            if stem == "莉々子-ep2":
                node_meta["ending"] = "龙闲莉莉子 END"
            else:
                node_meta["ending"] = "支线结局 · 莉莉子篇"

        return nid, node_meta, frames, out_edges

    nid_to_seg: Dict[str, Tuple[str, Tuple[int, int]]] = {get_node_id(st, sp[0], sp[1]): (st, sp) for st, sp in segments_order}
    seg_init_state: Dict[str, Tuple[str, tuple, tuple]] = {nid: DEFAULT_STATE for nid in nid_to_seg}

    queue: deque[str] = deque(["rir_00"])
    for st, sp in segments_order:
        nid = get_node_id(st, sp[0], sp[1])
        if sp == (0, 1) and nid != "rir_00":
            queue.append(nid)
    seen_seeded = set(queue)
    while queue:
        cur_nid = queue.popleft()
        st, sp = nid_to_seg[cur_nid]
        _, _, _, edges = trace_segment(st, sp, seg_init_state[cur_nid], emit_frames=False)
        for tgt_nid, tgt_state in edges:
            if tgt_nid not in nid_to_seg:
                continue
            if seg_init_state[tgt_nid] == DEFAULT_STATE and tgt_state != DEFAULT_STATE:
                seg_init_state[tgt_nid] = tgt_state
                queue.append(tgt_nid)
            elif tgt_nid not in seen_seeded:
                seen_seeded.add(tgt_nid)
                queue.append(tgt_nid)

    for stem, sp in segments_order:
        nid = get_node_id(stem, sp[0], sp[1])
        nid, node_meta, frames, _ = trace_segment(stem, sp, seg_init_state[nid], emit_frames=True)
        nodes[nid] = node_meta
        (FRAMES_DIR / f"{nid}.json").write_text(
            json.dumps(frames, ensure_ascii=False, separators=(",", ":")),
            "utf-8",
        )

    for nid, n in nodes.items():
        for ch in n.get("choices", []):
            assert ch["to"] == "@end" or ch["to"] in nodes, f"Dangling choice target {ch['to']} from {nid}"
        for nx in n.get("next", []):
            assert nx["to"] == "@end" or nx["to"] in nodes, f"Dangling next target {nx['to']} from {nid}"

    # Build concrete chapter list for ReRecall in chronological story order
    def chapter_sort_key(nid: str, nd: dict) -> Optional[Tuple[int, int, int, str, str]]:
        if not nid.startswith("rir_") or "_b" in nid or "_h" in nid:
            return None
        rest = nid[len("rir_") :]
        if re.match(r"^\d+.*[abcd]$", rest):
            return None
        raw_title = (nd.get("title") or "").strip()
        m_num = re.match(r"^(\d+)(?:_(\d+))?$", rest)
        if m_num:
            n1 = int(m_num.group(1))
            n2 = int(m_num.group(2)) if m_num.group(2) else 0
            label = f"{n1:02d}-{n2}" if m_num.group(2) else f"{n1:02d}"
            return (0, n1, n2, label, raw_title)
        if rest.startswith("ed"):
            m_ed = re.match(r"^ed(?:_(\d+))?$", rest)
            sub = int(m_ed.group(1)) if m_ed and m_ed.group(1) else 0
            label = f"ED-{sub}" if sub else "ED"
            return (1, sub, 0, label, raw_title)
        if rest.startswith("ep"):
            m_ep = re.match(r"^ep(\d+)$", rest)
            sub = int(m_ep.group(1)) if m_ep else 0
            label = f"EP-{sub}" if sub else "EP"
            return (2, sub, 0, label, raw_title)
        return (3, 0, 0, rest, raw_title)

    matched = []
    for nid, nd in nodes.items():
        ck = chapter_sort_key(nid, nd)
        if ck is None:
            continue
        _, _, _, label, raw_title = ck
        matched.append((ck, {"title": f"{label} · {raw_title}" if raw_title else label, "node": nid}))
    matched.sort(key=lambda x: x[0])
    chapters = [it for _, it in matched]
    directory = [{"id": "rir", "title": f"龙闲莉莉子线（{len(chapters)}章）", "items": chapters}]

    memories = []
    for me in sorted(memory_entries, key=lambda x: (x["charIdx"], x["order"])):
        bi, ci = me["targetPos"]
        tgt_nid = get_node_id(me["targetFile"], bi, ci)
        memories.append(
            {
                "id": me["id"],
                "charId": "rir",
                "char": "莉莉子",
                "title": f"#{me['order']} · {nodes[tgt_nid]['title']}",
                "node": tgt_nid,
            }
        )

    graph = {
        "version": 1,
        "initial": "rir_00",
        "migrations": {},
        "directory": directory,
        "memories": memories,
        "nodes": nodes,
    }
    (CONV_DIR / "graph.json").write_text(json.dumps(graph, ensure_ascii=False, indent=2), "utf-8")

    # Build CG gallery from extra_cgmode
    groups: List[dict] = []
    for gkey, gval in (list_win_csv.get("extra_cgmode") or {}).items():
        vals = gval if isinstance(gval, list) else [gval[k] for k in sorted(x for x in gval if isinstance(x, int))] if isinstance(gval, dict) else []
        if len(vals) < 3:
            continue
        ord_idx = int(vals[1])
        variants: List[dict] = []
        for item_cg in vals[2:]:
            cg_name = str(item_cg).lower()
            p_hint = f":sd/{gkey}/" if cg_name.startswith("sd_") else f":ev/{gkey}/"
            cand_vfs = (
                f"image\\sd\\{gkey}\\{cg_name}.png"
                if cg_name.startswith("sd_")
                else f"image\\ev\\{gkey}\\{cg_name}.png"
            )
            if not vfs.exists(cand_vfs):
                continue
            w_path, _ = reg.resolve_bg(p_hint, cg_name)
            variants.append({"id": cg_name, "src": w_path})
        if not variants:
            continue
        groups.append(
            {
                "id": gkey,
                "order": ord_idx,
                "label": gkey.upper(),
                "thumb": variants[0]["src"],
                "items": variants,
            }
        )

    groups.sort(key=lambda x: x["order"])
    gallery = {"tabs": [{"id": "rir", "label": "龙闲莉莉子", "groups": groups}]}
    (CONV_DIR / "gallery.json").write_text(json.dumps(gallery, ensure_ascii=False, indent=2), "utf-8")

    export_plan = {
        "backgrounds": list(reg.bg_assets.values()),
        "bodies": [],
        "faces": list(reg.fg_faces.values()),
    }
    for b_watch, b_info in reg.fg_bodies.items():
        offsets = sorted(reg.body_y_offsets.get(b_watch, {b_info["origPos"][1]}))
        b_info["observedTops"] = offsets
        export_plan["bodies"].append(b_info)

    (PROBE_DIR / "image_export_plan.json").write_text(
        json.dumps(export_plan, ensure_ascii=False, indent=2), "utf-8"
    )

    image_map_rep = {
        "unresolvedCount": len(reg.unresolved),
        "unresolved": reg.unresolved,
        "backgroundsCount": len(reg.bg_assets),
        "spriteBodiesCount": len(reg.fg_bodies),
        "spriteFacesCount": len(reg.fg_faces),
        "galleryGroupsTotal": len(groups),
        "galleryVariantsTotal": sum(len(g["items"]) for g in groups),
    }
    (STOP1_DIR / "image-map.json").write_text(json.dumps(image_map_rep, ensure_ascii=False, indent=2), "utf-8")

    sprite_conv = {
        "sourceStage": [STAGE_W, STAGE_H],
        "watchStage": [WATCH_W, WATCH_H],
        "scale": SCALE,
        "bodyCount": len(reg.fg_bodies),
        "faceCount": len(reg.fg_faces),
        "sampleMappings": dict(list(reg.sprite_table.items())[:80]),
    }
    (REPORTS_DIR / "sprite-conversion.json").write_text(
        json.dumps(sprite_conv, ensure_ascii=False, indent=2), "utf-8"
    )

    total_frames = sum(n["count"] for n in nodes.values())
    total_choices = sum(len(n.get("choices", [])) for n in nodes.values())
    endings = [n["ending"] for n in nodes.values() if "ending" in n]
    print(
        "PREPARE_STORY_OK",
        json.dumps(
            {
                "nodes": len(nodes),
                "totalFrames": total_frames,
                "choices": total_choices,
                "endings": endings,
                "chapters": len(chapters),
                "memories": len(memories),
                "unresolvedImages": len(reg.unresolved),
                "bgs": len(reg.bg_assets),
                "bodies": len(reg.fg_bodies),
                "faces": len(reg.fg_faces),
                "galleryGroups": len(groups),
            },
            ensure_ascii=False,
        ),
    )
    assert len(reg.unresolved) == 0, f"Unresolved images found: {reg.unresolved[:10]}"


if __name__ == "__main__":
    compile_story()

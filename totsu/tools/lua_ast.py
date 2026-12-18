"""Pure-Python recursive-descent parser for Artemis .ast and .tbl Lua table files."""
from __future__ import annotations

import re
from typing import Any


def parse_lua_table(src: str, strip_prefix: str = "") -> Any:
    """Parse an Artemis .ast (`ast={...}`) or .tbl (`init={...}` / `exfgtable={...}`) string."""
    n = len(src)
    i = 0

    def skip_ws() -> None:
        nonlocal i
        while i < n:
            c = src[i]
            if c in " \t\r\n":
                i += 1
            elif src[i : i + 2] == "--":
                i += 2
                if src[i : i + 2] == "[[":
                    end = src.find("]]", i + 2)
                    i = n if end < 0 else end + 2
                else:
                    while i < n and src[i] not in "\r\n":
                        i += 1
            else:
                break

    def parse_str() -> str:
        nonlocal i
        q = src[i]
        i += 1
        out: list[str] = []
        while i < n:
            c = src[i]
            if c == q:
                i += 1
                return "".join(out)
            if c == "\\":
                i += 1
                if i >= n:
                    break
                esc = src[i]
                i += 1
                if esc == "n":
                    out.append("\n")
                elif esc == "r":
                    out.append("\r")
                elif esc == "t":
                    out.append("\t")
                elif esc == "\\":
                    out.append("\\")
                elif esc == '"':
                    out.append('"')
                elif esc == "'":
                    out.append("'")
                elif esc.isdigit():
                    num = esc
                    for _ in range(2):
                        if i < n and src[i].isdigit():
                            num += src[i]
                            i += 1
                        else:
                            break
                    out.append(chr(int(num)))
                else:
                    out.append(esc)
            else:
                out.append(c)
                i += 1
        return "".join(out)

    def parse_val() -> Any:
        nonlocal i
        skip_ws()
        c = src[i]
        if c == "{":
            return parse_tbl()
        if c in ('"', "'"):
            return parse_str()
        if src[i : i + 4] == "true" and (i + 4 >= n or not (src[i + 4].isalnum() or src[i + 4] == "_")):
            i += 4
            return True
        if src[i : i + 5] == "false" and (i + 5 >= n or not (src[i + 5].isalnum() or src[i + 5] == "_")):
            i += 5
            return False
        if src[i : i + 3] == "nil" and (i + 3 >= n or not (src[i + 3].isalnum() or src[i + 3] == "_")):
            i += 3
            return None
        m = re.match(r"-?(?:0x[0-9a-fA-F]+|\d+(?:\.\d+)?|\.\d+)", src[i:])
        if m:
            s = m.group(0)
            i += len(s)
            if s.startswith(("0x", "-0x")):
                return int(s, 16)
            return float(s) if "." in s else int(s)
        m2 = re.match(r"[A-Za-z_][A-Za-z0-9_]*", src[i:])
        if m2:
            i += len(m2.group(0))
            return m2.group(0)
        raise ValueError(f"Unexpected token at {i}: {src[i:i+32]!r}")

    def parse_tbl() -> Any:
        nonlocal i
        assert src[i] == "{"
        i += 1
        arr: list[Any] = []
        mp: dict[Any, Any] = {}
        while True:
            skip_ws()
            if i >= n:
                break
            if src[i] == "}":
                i += 1
                break
            if src[i] == "[":
                i += 1
                key = parse_val()
                skip_ws()
                assert src[i] == "]", f"Expected ] at {i}: {src[i:i+20]!r}"
                i += 1
                skip_ws()
                assert src[i] == "=", f"Expected = at {i}: {src[i:i+20]!r}"
                i += 1
                val = parse_val()
                mp[key] = val
            else:
                m = re.match(r"([A-Za-z_][A-Za-z0-9_]*)\s*=(?!=)", src[i:])
                if m:
                    key = m.group(1)
                    i += len(m.group(0))
                    val = parse_val()
                    mp[key] = val
                else:
                    val = parse_val()
                    arr.append(val)
            skip_ws()
            if i < n and src[i] in (",", ";"):
                i += 1
        if arr and not mp:
            return arr
        if mp and not arr:
            return mp
        for idx, v in enumerate(arr, 1):
            mp[idx] = v
        return mp

    skip_ws()
    if strip_prefix:
        m = re.search(r"(?:^|\n)\s*" + strip_prefix + r"\s*=\s*", src[i:])
        if m:
            i += m.end()
    else:
        m = re.match(r"[A-Za-z_][A-Za-z0-9_]*\s*=\s*", src[i:])
        if m:
            i += len(m.group(0))
    return parse_tbl()

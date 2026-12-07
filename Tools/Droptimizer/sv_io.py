"""Pure-stdlib parser & writer for WoW 3.3.5a SavedVariables (Simulationcraft.lua)."""

import glob
import os
import re

_TOKEN_RE = re.compile(
    r"""
    \s*(?:
        (?P<COMMENT>--[^\n]*)
      | (?P<STRING>"(?:\\.|[^"\\])*")
      | (?P<NUMBER>-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)
      | (?P<IDENT>[A-Za-z_][A-Za-z0-9_]*)
      | (?P<SYM>[{}\[\]=,])
    )
    """,
    re.VERBOSE,
)


def _unescape_lua_string(raw: str) -> str:
    s = raw[1:-1]
    out = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "\\" and i + 1 < n:
            nxt = s[i + 1]
            if nxt == "n":
                out.append("\n")
            elif nxt == "r":
                out.append("\r")
            elif nxt == "t":
                out.append("\t")
            elif nxt == '"':
                out.append('"')
            elif nxt == "\\":
                out.append("\\")
            else:
                out.append(nxt)
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _tokenize(text: str):
    pos = 0
    n = len(text)
    tokens = []
    while pos < n:
        m = _TOKEN_RE.match(text, pos)
        if not m:
            if text[pos].isspace():
                pos += 1
                continue
            raise ValueError(f"Unexpected character at {pos}: {text[pos:pos+20]!r}")
        pos = m.end()
        kind = m.lastgroup
        if kind and kind != "COMMENT":
            tokens.append((kind, m.group(kind)))
    return tokens


class _Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else (None, None)

    def consume(self, expected=None):
        tok = self.peek()
        if expected is not None and tok[1] != expected:
            raise ValueError(f"Expected {expected!r}, got {tok!r}")
        self.pos += 1
        return tok

    def parse_value(self):
        kind, val = self.peek()
        if val == "{":
            return self.parse_table()
        if kind == "STRING":
            self.pos += 1
            return _unescape_lua_string(val)
        if kind == "NUMBER":
            self.pos += 1
            return float(val) if ("." in val or "e" in val or "E" in val) else int(val)
        if kind == "IDENT":
            self.pos += 1
            if val == "true":
                return True
            if val == "false":
                return False
            if val == "nil":
                return None
            return val
        raise ValueError(f"Unexpected token in value: {(kind, val)!r}")

    def parse_table(self):
        self.consume("{")
        items = {}
        array_idx = 1
        has_explicit_keys = False
        while True:
            kind, val = self.peek()
            if val == "}":
                self.pos += 1
                break
            if val == "[":
                has_explicit_keys = True
                self.pos += 1
                key = self.parse_value()
                self.consume("]")
                self.consume("=")
                items[key] = self.parse_value()
            elif kind == "IDENT" and self.pos + 1 < len(self.tokens) and self.tokens[self.pos + 1][1] == "=":
                has_explicit_keys = True
                self.pos += 1
                self.consume("=")
                items[val] = self.parse_value()
            else:
                items[array_idx] = self.parse_value()
                array_idx += 1

            if self.peek()[1] == ",":
                self.pos += 1

        if not items:
            return {}
        if not has_explicit_keys and all(isinstance(k, int) for k in items):
            return [items[i] for i in range(1, len(items) + 1)]
        if all(isinstance(k, int) for k in items) and set(items.keys()) == set(range(1, len(items) + 1)):
            return [items[i] for i in range(1, len(items) + 1)]
        return items


def parse_lua_table(text: str) -> dict:
    """Parse the first top-level Lua table assignment in a SavedVariables file."""
    tokens = _tokenize(text)
    p = _Parser(tokens)
    while p.pos < len(tokens):
        kind, val = p.peek()
        if kind == "IDENT" and p.pos + 1 < len(tokens) and tokens[p.pos + 1][1] == "=":
            p.pos += 2
            return p.parse_value()
        p.pos += 1
    return {}


def _escape_lua_string(s: str) -> str:
    return (
        '"'
        + s.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
        + '"'
    )


def serialize_lua_value(val, indent: int = 0) -> str:
    pad = "\t" * indent
    inner_pad = "\t" * (indent + 1)
    if val is None:
        return "nil"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, str):
        return _escape_lua_string(val)
    if isinstance(val, list):
        if not val:
            return "{}"
        lines = ["{"]
        for item in val:
            lines.append(f"{inner_pad}{serialize_lua_value(item, indent + 1)},")
        lines.append(f"{pad}}}")
        return "\n".join(lines)
    if isinstance(val, dict):
        if not val:
            return "{}"
        lines = ["{"]
        for k, v in val.items():
            key_str = f"[{k}]" if isinstance(k, int) else f"[{_escape_lua_string(str(k))}]"
            lines.append(f"{inner_pad}{key_str} = {serialize_lua_value(v, indent + 1)},")
        lines.append(f"{pad}}}")
        return "\n".join(lines)
    return "nil"


def read_saved_variables(path: str) -> dict:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return parse_lua_table(f.read())


def write_droptimizer_results(path: str, results: dict) -> None:
    db = read_saved_variables(path) if os.path.exists(path) else {}
    if not isinstance(db, dict):
        db = {}
    if "global" not in db or not isinstance(db["global"], dict):
        db["global"] = {}
    db["global"]["droptimizerResults"] = results

    content = "\nSimulationCraftDB = " + serialize_lua_value(db, 0) + "\n"
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(content)
    os.replace(tmp_path, path)


def find_saved_variables_files(wow_root: str) -> list:
    pattern = os.path.join(wow_root, "WTF", "Account", "*", "SavedVariables", "Simulationcraft.lua")
    return sorted(glob.glob(pattern))

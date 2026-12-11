"""A small YAML reader for kit profiles, so setup works without PyYAML.

It reads the subset that profiles use:
  - comments, blank lines
  - nested maps (indentation), block lists ("- item", "- key: value")
  - flow lists and flow maps on one line: [a, b]  { k: v, k2: [x] }
  - double-quoted, single-quoted and plain scalars (null, booleans, numbers, text)

Anything else (anchors, tags, multi-line scalars, tabs, multi-line flow) raises
YamlError with a line number. It never guesses.

load_yaml() uses PyYAML when it is installed and this reader otherwise.
"""

import json
import re
from pathlib import Path
from typing import Any, List, Optional, Tuple


class YamlError(ValueError):
    pass


_INT = re.compile(r"^[-+]?(0|[1-9][0-9]*)$")
_FLOAT = re.compile(r"^[-+]?([0-9]+\.[0-9]*|\.[0-9]+)([eE][-+]?[0-9]+)?$")
_NULLS = {"null", "Null", "NULL", "~"}
_TRUE = {"true", "True", "TRUE"}
_FALSE = {"false", "False", "FALSE"}
_BAD_START = "|>&*!%@`"


def load_yaml(text: str) -> Any:
    """Parse with PyYAML when available, otherwise with this module."""
    try:
        import yaml  # type: ignore
    except ImportError:
        return loads(text)
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as exc:  # keep one error type for callers
        raise YamlError(str(exc)) from exc


def load_file(path: Path) -> Any:
    return load_yaml(Path(path).read_text(encoding="utf-8"))


def _strip_comment(line: str) -> str:
    """Remove a trailing comment. A quote only opens a string at the start of a token."""
    quote = ""
    prev = " "
    for i, ch in enumerate(line):
        if quote:
            if quote == '"' and ch == "\\":
                continue
            if ch == quote:
                quote = ""
        elif ch in "\"'" and prev in " \t[{,:-":
            quote = ch
        elif ch == "#" and prev in " \t":
            return line[:i]
        prev = ch
    return line


class _Line:
    __slots__ = ("no", "indent", "text")

    def __init__(self, no: int, indent: int, text: str):
        self.no, self.indent, self.text = no, indent, text


def _split_lines(text: str) -> List[_Line]:
    out: List[_Line] = []
    if text.startswith("\ufeff"):
        text = text[1:]
    for no, raw in enumerate(text.splitlines(), 1):
        body = _strip_comment(raw).rstrip()
        if not body.strip():
            continue
        stripped = body.lstrip(" ")
        lead = body[: len(body) - len(stripped)]
        if "\t" in lead or stripped.startswith("\t"):
            raise YamlError("line %d: tabs are not allowed for indentation" % no)
        if stripped in ("---", "...") or stripped.startswith("--- "):
            if out or stripped.startswith("--- ") or stripped == "...":
                raise YamlError("line %d: document markers are not supported here" % no)
            continue
        out.append(_Line(no, len(lead), stripped))
    return out


def loads(text: str) -> Any:
    lines = _split_lines(text)
    if not lines:
        return None
    value, pos = _block(lines, 0, lines[0].indent)
    if pos != len(lines):
        raise YamlError("line %d: unexpected content (check the indentation)" % lines[pos].no)
    return value


def _is_item(text: str) -> bool:
    return text == "-" or text.startswith("- ")


def _block(lines: List[_Line], pos: int, indent: int) -> Tuple[Any, int]:
    if _is_item(lines[pos].text):
        return _list(lines, pos, indent)
    return _map(lines, pos, indent)


def _list(lines: List[_Line], pos: int, indent: int) -> Tuple[list, int]:
    items: list = []
    while pos < len(lines) and lines[pos].indent == indent and _is_item(lines[pos].text):
        line = lines[pos]
        rest = line.text[1:]
        stripped = rest.lstrip(" ")
        if not stripped:
            # "-" alone: the item is the nested block, or null
            if pos + 1 < len(lines) and lines[pos + 1].indent > indent:
                value, pos = _block(lines, pos + 1, lines[pos + 1].indent)
            else:
                value, pos = None, pos + 1
            items.append(value)
            continue
        offset = indent + 1 + (len(rest) - len(stripped))
        if _split_key(stripped, line.no) is not None:
            # "- key: value": a map whose first line sits at the item's content column
            lines[pos] = _Line(line.no, offset, stripped)
            value, pos = _map(lines, pos, offset)
        else:
            value, pos = _scalar_or_flow(stripped, line.no), pos + 1
        items.append(value)
    if pos < len(lines) and lines[pos].indent > indent:
        raise YamlError("line %d: unexpected indentation" % lines[pos].no)
    return items, pos


def _quoted_key(text: str) -> bool:
    q = text[0]
    end = text.find(q, 1)
    while q == '"' and end > 0 and text[end - 1] == "\\":
        end = text.find(q, end + 1)
    return end > 0 and text[end + 1 : end + 2] == ":"


def _split_key(text: str, no: int) -> Optional[Tuple[str, str]]:
    """Return (key, rest) when text is "key: rest" or "key:", otherwise None."""
    if text[0] in "[{":
        return None
    if text[0] in "\"'":
        if not _quoted_key(text):
            return None
        q = text[0]
        end = text.find(q, 1)
        while q == '"' and text[end - 1] == "\\":
            end = text.find(q, end + 1)
        key = _scalar_or_flow(text[: end + 1], no)
        rest = text[end + 2 :]
        if rest and not rest.startswith(" "):
            return None
        return str(key), rest.strip()
    m = re.search(r":(?: |$)", text)
    if not m:
        return None
    return text[: m.start()].strip(), text[m.end():].strip()


def _map(lines: List[_Line], pos: int, indent: int) -> Tuple[dict, int]:
    result: dict = {}
    while pos < len(lines) and lines[pos].indent == indent and not _is_item(lines[pos].text):
        line = lines[pos]
        split = _split_key(line.text, line.no)
        if split is None:
            raise YamlError("line %d: expected 'key: value', found %r" % (line.no, line.text))
        key, rest = split
        if not key:
            raise YamlError("line %d: empty key" % line.no)
        if key[0] in _BAD_START:
            raise YamlError("line %d: unsupported key %r" % (line.no, key))
        if key in result:
            raise YamlError("line %d: duplicate key %r" % (line.no, key))
        if rest:
            result[key] = _scalar_or_flow(rest, line.no)
            pos += 1
        elif pos + 1 < len(lines) and lines[pos + 1].indent > indent:
            result[key], pos = _block(lines, pos + 1, lines[pos + 1].indent)
        elif pos + 1 < len(lines) and lines[pos + 1].indent == indent and _is_item(lines[pos + 1].text):
            result[key], pos = _list(lines, pos + 1, indent)  # "key:" then "- item" at the same column
        else:
            result[key] = None
            pos += 1
    if pos < len(lines) and lines[pos].indent > indent:
        raise YamlError("line %d: unexpected indentation" % lines[pos].no)
    if pos < len(lines) and lines[pos].indent == indent and _is_item(lines[pos].text):
        raise YamlError("line %d: a list item cannot follow map keys here" % lines[pos].no)
    return result, pos


# ---- scalars and flow collections -------------------------------------------------

def _scalar_or_flow(text: str, no: int) -> Any:
    value, end = _value(text, 0, no, flow=False)
    if text[end:].strip():
        raise YamlError("line %d: unexpected text after value: %r" % (no, text[end:].strip()))
    return value


def _skip(text: str, i: int) -> int:
    while i < len(text) and text[i] in " ":
        i += 1
    return i


def _value(text: str, i: int, no: int, flow: bool) -> Tuple[Any, int]:
    i = _skip(text, i)
    if i >= len(text):
        return None, i
    ch = text[i]
    if ch == "[":
        return _flow_list(text, i, no)
    if ch == "{":
        return _flow_map(text, i, no)
    if ch == '"':
        return _double(text, i, no)
    if ch == "'":
        return _single(text, i, no)
    if ch in _BAD_START:
        raise YamlError("line %d: unsupported YAML syntax starting with %r" % (no, ch))
    return _plain(text, i, no, flow)


def _double(text: str, i: int, no: int) -> Tuple[str, int]:
    j = i + 1
    while j < len(text):
        if text[j] == "\\":
            j += 2
            continue
        if text[j] == '"':
            raw = text[i : j + 1]
            try:
                return json.loads(raw), j + 1
            except ValueError:
                raise YamlError("line %d: unsupported escape in %s" % (no, raw))
        j += 1
    raise YamlError("line %d: unterminated double-quoted string" % no)


def _single(text: str, i: int, no: int) -> Tuple[str, int]:
    out = []
    j = i + 1
    while j < len(text):
        if text[j] == "'":
            if text[j + 1 : j + 2] == "'":
                out.append("'")
                j += 2
                continue
            return "".join(out), j + 1
        out.append(text[j])
        j += 1
    raise YamlError("line %d: unterminated single-quoted string" % no)


def _plain(text: str, i: int, no: int, flow: bool) -> Tuple[Any, int]:
    j = i
    while j < len(text):
        ch = text[j]
        if flow and ch in ",]}":
            break
        if flow and ch == ":" and text[j + 1 : j + 2] in (" ", ""):
            break
        if not flow and ch == ":" and text[j + 1 : j + 2] in (" ", ""):
            raise YamlError("line %d: 'key: value' is not allowed inside a plain value; quote it" % no)
        j += 1
    token = text[i:j].strip()
    return _typed(token), j


def _typed(token: str) -> Any:
    if token == "":
        return None
    if token in _NULLS:
        return None
    if token in _TRUE:
        return True
    if token in _FALSE:
        return False
    if _INT.match(token):
        return int(token)
    if _FLOAT.match(token):
        return float(token)
    return token


def _flow_list(text: str, i: int, no: int) -> Tuple[list, int]:
    items: list = []
    i = _skip(text, i + 1)
    if text[i : i + 1] == "]":
        return items, i + 1
    while True:
        value, i = _value(text, i, no, flow=True)
        i = _skip(text, i)
        if text[i : i + 1] == ":" and text[i + 1 : i + 2] in (" ", ""):
            raise YamlError("line %d: a map inside a flow list is not supported" % no)
        items.append(value)
        c = text[i : i + 1]
        if c == ",":
            i = _skip(text, i + 1)
            if text[i : i + 1] == "]":
                return items, i + 1
            continue
        if c == "]":
            return items, i + 1
        raise YamlError("line %d: unterminated or malformed [list] (multi-line flow is not supported)" % no)


def _flow_map(text: str, i: int, no: int) -> Tuple[dict, int]:
    result: dict = {}
    i = _skip(text, i + 1)
    if text[i : i + 1] == "}":
        return result, i + 1
    while True:
        key, i = _value(text, i, no, flow=True)
        i = _skip(text, i)
        if text[i : i + 1] != ":":
            raise YamlError("line %d: expected ':' after key %r in {map}" % (no, key))
        if not isinstance(key, str):
            key = "null" if key is None else str(key).lower() if isinstance(key, bool) else str(key)
        if key in result:
            raise YamlError("line %d: duplicate key %r" % (no, key))
        value, i = _value(text, i + 1, no, flow=True)
        result[key] = value
        i = _skip(text, i)
        c = text[i : i + 1]
        if c == ",":
            i = _skip(text, i + 1)
            if text[i : i + 1] == "}":
                return result, i + 1
            continue
        if c == "}":
            return result, i + 1
        raise YamlError("line %d: unterminated or malformed {map} (multi-line flow is not supported)" % no)

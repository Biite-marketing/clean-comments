#!/usr/bin/env python3
"""Count, estimate, and ratchet down the comments in a codebase.

Subcommands:
  estimate [paths...] [--json]          How many comment lines there are, and how many lines deleting them would shed.
  baseline [paths...] --file F          Write a baseline of countable comments per file.
  check    [paths...] --file F          Fail if any file has more countable comments than the baseline allows.
           [--update]                   Also lower the baseline to the current counts (it never goes up this way).
  bump     <files...> --file F          Raise the baseline for the named files to their current counts, on purpose.

With no paths, every tracked file (`git ls-files`) under the current directory is scanned; outside git,
every file. Only source files with a known comment syntax are counted, and vendored or generated
directories are skipped.

A "countable" comment is one the ratchet holds down. These are exempt and never counted:
license headers, tool directives (lint suppressions, formatter switches, SAFETY, shebangs, type
checker pragmas), and doc comments on public symbols. An exempt suppression of a correctness rule is
still an Excuse; the ratchet just cannot tell which rules are about style, so the skill judges those.

The scanner is heuristic and standard-library only, so it can be copied into any repository and run
in CI. It reads string literals well enough to ignore "http://..." and "#" inside strings, but it is
not a parser. Python files are read with the tokenize and ast modules and are exact.

Exit codes: 0 ok, 1 the check failed, 2 usage or I/O error.
"""
import argparse
import ast
import fnmatch
import io
import json
import os
import re
import subprocess
import sys
import tokenize

VERSION = 1

STYLES = {
    "slash": {"line": ["//"], "block": [("/*", "*/")]},
    "hash": {"line": ["#"], "block": []},
    "dash": {"line": ["--"], "block": []},
    "semi": {"line": [";"], "block": []},
    "markup": {"line": [], "block": [("<!--", "-->")]},
}
EXT_STYLE = {
    **{e: "slash" for e in ["c", "h", "cc", "cpp", "cxx", "hpp", "hh", "cs", "java", "kt", "kts", "scala",
                             "swift", "go", "rs", "dart", "js", "jsx", "mjs", "cjs", "ts", "tsx", "mts",
                             "cts", "php", "scss", "less", "groovy", "gradle", "proto", "zig", "sol"]},
    **{e: "hash" for e in ["py", "pyi", "rb", "sh", "bash", "zsh", "fish", "pl", "pm", "r", "yaml", "yml",
                            "toml", "ex", "exs", "tf", "nix", "ps1", "cmake", "mk", "dockerfile"]},
    **{e: "dash" for e in ["sql", "lua", "hs", "elm"]},
    **{e: "semi" for e in ["clj", "cljs", "lisp", "el", "scm"]},
    **{e: "markup" for e in ["html", "htm", "xml", "vue", "svelte"]},
    "css": "slash",
}
EXTRA_BLOCKS = {"lua": [("--[[", "]]")], "hs": [("{-", "-}")], "elm": [("{-", "-}")],
                "vue": [("/*", "*/")], "svelte": [("/*", "*/")], "rb": [("=begin", "=end")]}
EXTRA_LINES = {"vue": ["//"], "svelte": ["//"], "php": ["#"]}
NAMED_FILES = {"Makefile": "mk", "Dockerfile": "dockerfile", "CMakeLists.txt": "cmake", "Rakefile": "rb",
               "Gemfile": "rb"}
SKIP_DIRS = {".git", "node_modules", "vendor", "third_party", "third-party", "external", "dist", "build",
             "out", "target", "coverage", "__pycache__", ".venv", "venv", "env", ".tox", ".next", ".nuxt",
             "generated", "gen", ".gradle", "Pods", "bower_components", ".mypy_cache", ".pytest_cache"}
SKIP_FILES = ["*.min.js", "*.min.css", "*.bundle.js", "*.pb.go", "*_pb2.py", "*.generated.*", "*.g.dart",
              "*.lock", "package-lock.json", "comment_ratchet.py"]

DIRECTIVE = re.compile(
    r"eslint-(disable|enable)|@ts-(ignore|expect-error|nocheck|check)|biome-ignore|oxlint-|prettier-ignore|"
    r"\bnoqa\b|type:\s*ignore|pyright:|pylint:|\bnosec\b|mypy:|fmt:\s*(off|on|skip)|isort:|pragma|"
    r"\bnolint\b|lint:ignore|go:(build|generate|embed|linkname|noinline|nosplit)|\+build|"
    r"rustfmt::|clippy::|\bSAFETY:|clang-format|NOLINT|istanbul ignore|c8 ignore|v8 ignore|"
    r"rubocop:|shellcheck|frozen_string_literal|-\*-.*coding|coding[:=]|vim?:|webpackChunkName|"
    r"@(jsx|flow|license|preserve|vite-ignore)|sourceMappingURL|<reference |#region|#endregion|"
    r"swiftlint:|ktlint|detekt|SuppressWarnings|ReSharper|CHECKSTYLE|NOSONAR|codespell:|spellchecker:|cspell:",
    re.IGNORECASE)
LICENSE = re.compile(r"copyright|spdx-license|licen[cs]ed? under|all rights reserved|\(c\) \d{4}|"
                     r"permission is hereby granted|apache license|gnu general public|mit license", re.IGNORECASE)
GO_EXPORTED = re.compile(r"^(func\s+(\([^)]*\)\s*)?|type\s+|var\s+|const\s+)[A-Z]|^package\s")
EXPORTED_DECL = re.compile(r"^(export\s|public\s|pub(\(crate\))?\s|module\.exports|exports\.)")


def ext_of(path):
    base = os.path.basename(path)
    if base in NAMED_FILES:
        return NAMED_FILES[base]
    return base.rsplit(".", 1)[-1].lower() if "." in base else ""


def is_source(path):
    base = os.path.basename(path)
    if any(fnmatch.fnmatch(base, pat) for pat in SKIP_FILES):
        return False
    parts = path.replace("\\", "/").split("/")[:-1]
    if any(p in SKIP_DIRS for p in parts):
        return False
    return ext_of(path) in EXT_STYLE


# --------------------------------------------------------------------------- scanning

class Comment:
    __slots__ = ("start", "end", "text", "full_line", "kind")

    def __init__(self, start, end, text, full_line):
        self.start, self.end, self.text, self.full_line = start, end, text, full_line
        self.kind = "comment"

    @property
    def lines(self):
        return self.end - self.start + 1


def scan_python(src):
    comments = []
    lines = src.splitlines()
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return scan_generic(src, "py")
    for tok in tokens:
        if tok.type == tokenize.COMMENT:
            row, col = tok.start
            full = not lines[row - 1][:col].strip()
            comments.append(Comment(row, row, tok.string, full))
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return comments
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body = getattr(node, "body", [])
        if not body or not isinstance(body[0], ast.Expr):
            continue
        val = body[0].value
        if not (isinstance(val, ast.Constant) and isinstance(val.value, str)):
            continue
        c = Comment(body[0].lineno, body[0].end_lineno, val.value, True)
        name = getattr(node, "name", "")
        private = name.startswith("_") and not (name.startswith("__") and name.endswith("__"))
        c.kind = "docstring-private" if private else "doc"
        comments.append(c)
    return comments


def scan_generic(src, ext):
    style = STYLES[EXT_STYLE[ext]]
    line_markers = style["line"] + EXTRA_LINES.get(ext, [])
    blocks = style["block"] + EXTRA_BLOCKS.get(ext, [])
    hash_like = EXT_STYLE[ext] in ("hash", "semi") or "#" in line_markers
    quotes = {'"', "`"} if ext == "rs" else {'"', "'", "`"}
    if EXT_STYLE[ext] in ("hash", "dash", "semi", "markup") and ext not in ("php",):
        quotes = {'"', "'"}
    lines = src.splitlines()
    comments = []
    in_block = None
    in_quote = None
    for n, line in enumerate(lines, 1):
        i = 0
        code_seen = False
        if in_block is not None:
            start_n, end_marker, buf = in_block
            k = line.find(end_marker)
            if k < 0:
                buf.append(line)
                continue
            buf.append(line[:k + len(end_marker)])
            comments.append(Comment(start_n, n, "\n".join(buf), True))
            in_block = None
            i = k + len(end_marker)
            code_seen = bool(line[i:].strip())
            if code_seen:
                comments[-1].full_line = not line[i:].strip()
        while i < len(line):
            ch = line[i]
            if in_quote:
                if ch == "\\":
                    i += 2
                    continue
                if ch == in_quote:
                    in_quote = None
                i += 1
                continue
            if ch in quotes:
                in_quote = ch
                code_seen = True
                i += 1
                continue
            hit = None
            for start, end in blocks:
                if line.startswith(start, i):
                    hit = ("block", start, end)
                    break
            if hit is None:
                for m in line_markers:
                    if line.startswith(m, i):
                        if m == "#" and hash_like and i > 0 and not line[i - 1].isspace() and line[i - 1] not in ";{}()":
                            continue
                        if m == "#" and ext == "php" and line.startswith("#[", i):
                            continue
                        hit = ("line", m, None)
                        break
            if hit is None:
                if not ch.isspace():
                    code_seen = True
                i += 1
                continue
            kind, start, end = hit
            if kind == "line":
                comments.append(Comment(n, n, line[i:], not code_seen))
                break
            k = line.find(end, i + len(start))
            if k < 0:
                in_block = (n, end, [line[i:]])
                break
            text = line[i:k + len(end)]
            rest = line[k + len(end):]
            comments.append(Comment(n, n, text, not code_seen and not rest.strip()))
            i = k + len(end)
        if in_quote and in_quote != "`":
            in_quote = None
    if in_block is not None:
        start_n, _, buf = in_block
        comments.append(Comment(start_n, len(lines), "\n".join(buf), True))
    return comments


def classify(comments, lines, ext):
    """Mark exempt comments: license headers, tool directives, and public API docs."""
    first_code = next((i for i, l in enumerate(lines, 1)
                       if l.strip() and not any(c.start <= i <= c.end for c in comments)), len(lines) + 1)
    for c in comments:
        if c.kind == "docstring-private":
            c.kind = "comment"
            continue
        if c.kind == "doc":
            continue
        text = c.text
        if c.start == 1 and text.startswith("#!"):
            c.kind = "directive"
        elif DIRECTIVE.search(text):
            c.kind = "directive"
        elif c.start < first_code and c.start <= 40 and LICENSE.search(text):
            c.kind = "license"
        elif is_doc_comment(c, lines, ext, comments):
            c.kind = "doc"
    return comments


def is_doc_comment(c, lines, ext, comments):
    t = c.text.lstrip()
    if not c.full_line:
        return False
    nxt = next_code_line(c.end, lines, comments)
    if t.startswith("/**") or t.startswith("/*!") or t.startswith("//!") or (t.startswith("///") and not t.startswith("////")):
        if ext == "rs" and (t.startswith("//!") or t.startswith("/*!")):
            return True
        return nxt is not None and not nxt.startswith(("private ", "#[cfg(test)]")) and (
            ext not in ("ts", "tsx", "js", "jsx", "mjs", "cjs", "mts", "cts", "rs")
            or EXPORTED_DECL.match(nxt) is not None or ext in ("java", "kt", "cs", "php", "swift", "dart"))
    if ext == "go" and t.startswith("//") and nxt is not None:
        return GO_EXPORTED.match(nxt) is not None
    return False


def next_code_line(end, lines, comments):
    covered = set()
    for c in comments:
        if c.full_line:
            covered.update(range(c.start, c.end + 1))
    for i in range(end + 1, len(lines) + 1):
        if i in covered:
            continue
        s = lines[i - 1].strip()
        if s and not s.startswith(("@", "#[")):
            return s
    return None


def scan_file(path):
    ext = ext_of(path)
    try:
        with open(path, encoding="utf-8") as f:
            src = f.read()
    except (UnicodeDecodeError, OSError):
        return None
    lines = src.splitlines()
    comments = scan_python(src) if ext in ("py", "pyi") else scan_generic(src, ext)
    classify(comments, lines, ext)
    countable = [c for c in comments if c.kind == "comment"]
    return {
        "lines": len(lines),
        "blank": sum(1 for l in lines if not l.strip()),
        "countable": len(countable),
        "countable_full_lines": sum(c.lines for c in countable if c.full_line),
        "countable_inline": sum(1 for c in countable if not c.full_line),
        "exempt": {k: sum(c.lines for c in comments if c.kind == k) for k in ("license", "directive", "doc")},
        "comment_lines_total": sum(c.lines for c in comments if c.full_line),
    }


# --------------------------------------------------------------------------- file discovery

def discover(paths, excludes):
    files = []
    targets = paths or ["."]
    for t in targets:
        if os.path.isfile(t):
            files.append(os.path.normpath(t))
            continue
        listed = git_files(t)
        if listed is None:
            listed = [os.path.join(d, f) for d, ds, fs in os.walk(t)
                      for f in fs if not any(p in SKIP_DIRS for p in d.split(os.sep))]
        files.extend(os.path.normpath(f) for f in listed)
    out = []
    for f in sorted(set(files)):
        if not os.path.isfile(f) or not is_source(f):
            continue
        if any(fnmatch.fnmatch(f, pat) for pat in excludes):
            continue
        out.append(f.replace("\\", "/"))
    return out


def git_files(target):
    r = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", target],
                       capture_output=True)
    if r.returncode != 0:
        return None
    return [p for p in r.stdout.decode("utf-8", "replace").split("\0") if p]


def scan_all(files):
    result = {}
    for f in files:
        s = scan_file(f)
        if s is not None:
            result[f] = s
    return result


# --------------------------------------------------------------------------- commands

def cmd_estimate(args):
    stats = scan_all(discover(args.paths, args.exclude))
    tot = {"files": len(stats), "lines": 0, "blank": 0, "countable": 0, "countable_full_lines": 0,
           "countable_inline": 0, "license": 0, "directive": 0, "doc": 0}
    by_ext = {}
    for f, s in stats.items():
        for k in ("lines", "blank", "countable", "countable_full_lines", "countable_inline"):
            tot[k] += s[k]
        for k, v in s["exempt"].items():
            tot[k] += v
        e = by_ext.setdefault(ext_of(f), {"files": 0, "lines": 0, "shed": 0})
        e["files"] += 1
        e["lines"] += s["lines"]
        e["shed"] += s["countable_full_lines"]
    top = sorted(stats.items(), key=lambda kv: -kv[1]["countable_full_lines"])[:args.top]
    report = {
        "totals": tot,
        "lines_shed_if_all_countable_comments_go": tot["countable_full_lines"],
        "percent_of_lines": round(100 * tot["countable_full_lines"] / tot["lines"], 1) if tot["lines"] else 0.0,
        "inline_comments_removed_without_shedding_lines": tot["countable_inline"],
        "exempt_lines_kept": {k: tot[k] for k in ("license", "directive", "doc")},
        "by_extension": dict(sorted(by_ext.items(), key=lambda kv: -kv[1]["shed"])),
        "top_files": [{"file": f, "shed": s["countable_full_lines"], "inline": s["countable_inline"],
                       "lines": s["lines"]} for f, s in top if s["countable"]],
    }
    if args.json:
        print(json.dumps(report, indent=2))
        return 0
    print(f"Scanned {tot['files']} source files, {tot['lines']} lines ({tot['blank']} blank).")
    print(f"Lines shed by deleting every countable comment: {report['lines_shed_if_all_countable_comments_go']} "
          f"({report['percent_of_lines']}% of all lines).")
    print(f"Inline comments that would go without shedding a line: {tot['countable_inline']}.")
    print(f"Exempt and kept: {tot['license']} license, {tot['directive']} directive, {tot['doc']} public-doc lines.")
    if by_ext:
        print("\nBy extension (lines shed / files / lines):")
        for e, v in report["by_extension"].items():
            if v["shed"]:
                print(f"  .{e:<8} {v['shed']:>7} / {v['files']:>5} / {v['lines']:>8}")
    if report["top_files"]:
        print("\nMost comment lines:")
        for t in report["top_files"]:
            print(f"  {t['shed']:>5}  {t['file']}")
    print("\nThis is an upper bound: comments the cleanup keeps (foreign gotchas, external links) are counted.")
    return 0


def load_baseline(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"No baseline at {path}. Create one with: comment_ratchet.py baseline --file {path}", file=sys.stderr)
        sys.exit(2)
    if data.get("version") != VERSION:
        print(f"{path} has version {data.get('version')}, this script writes version {VERSION}.", file=sys.stderr)
        sys.exit(2)
    return data


def write_baseline(path, data):
    data["files"] = {k: v for k, v in sorted(data["files"].items()) if v > 0}
    data["total"] = sum(data["files"].values())
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def cmd_baseline(args):
    paths = args.paths or ["."]
    stats = scan_all(discover(paths, args.exclude))
    data = {"version": VERSION, "paths": paths, "exclude": args.exclude,
            "files": {f: s["countable"] for f, s in stats.items()}}
    write_baseline(args.file, data)
    print(f"Wrote {args.file}: {data['total']} countable comments in {len(data['files'])} files.")
    return 0


def cmd_check(args):
    data = load_baseline(args.file)
    paths = args.paths or data.get("paths") or ["."]
    excludes = args.exclude or data.get("exclude") or []
    stats = scan_all(discover(paths, excludes))
    allowed = data["files"]
    worse, better = [], []
    for f, s in stats.items():
        limit = allowed.get(f, 0)
        if s["countable"] > limit:
            worse.append((f, limit, s["countable"]))
        elif s["countable"] < limit:
            better.append((f, limit, s["countable"]))
    scanned = set(stats)
    gone = [f for f in allowed if f not in scanned and not args.paths]
    if worse:
        print("Comment ratchet failed. These files have more comments than the baseline allows:")
        for f, limit, now in worse:
            print(f"  {f}: {now} (allowed {limit})")
        print("\nDelete the new comments, or say in code what they said (a name, a type, a test).")
        print("If one is a real exception the scanner does not recognize (a vendor bug, an external link),")
        print(f"raise that file on purpose: comment_ratchet.py bump --file {args.file} <file>")
    if args.update and (better or gone):
        for f, _, now in better:
            allowed[f] = now
        for f in gone:
            allowed.pop(f, None)
        write_baseline(args.file, data)
        print(f"Ratchet tightened: {len(better)} files lowered, {len(gone)} removed files dropped. "
              f"Baseline total is now {data['total']}.")
    elif better or gone:
        print(f"{len(better)} files are below the baseline. Run with --update to lock in the gain.")
    if not worse:
        print(f"OK: {len(stats)} files within the comment baseline ({sum(s['countable'] for s in stats.values())} "
              f"countable comments, {sum(allowed.values())} allowed).")
    return 1 if worse else 0


def cmd_bump(args):
    data = load_baseline(args.file)
    for f in args.files:
        f = os.path.normpath(f).replace("\\", "/")
        s = scan_file(f) if os.path.isfile(f) and is_source(f) else None
        if s is None:
            print(f"Skipped {f}: not a source file the ratchet scans.", file=sys.stderr)
            continue
        old = data["files"].get(f, 0)
        data["files"][f] = s["countable"]
        print(f"{f}: {old} -> {s['countable']}")
    write_baseline(args.file, data)
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--exclude", action="append", default=[], help="glob of paths to skip (repeatable)")

    e = sub.add_parser("estimate", parents=[common], help="count comment lines and estimate lines shed")
    e.add_argument("paths", nargs="*")
    e.add_argument("--json", action="store_true")
    e.add_argument("--top", type=int, default=10)
    e.set_defaults(fn=cmd_estimate)

    b = sub.add_parser("baseline", parents=[common], help="write a baseline")
    b.add_argument("paths", nargs="*")
    b.add_argument("--file", default=".comment-baseline.json")
    b.set_defaults(fn=cmd_baseline)

    c = sub.add_parser("check", parents=[common], help="fail if comments went up")
    c.add_argument("paths", nargs="*")
    c.add_argument("--file", default=".comment-baseline.json")
    c.add_argument("--update", action="store_true", help="lower the baseline to current counts")
    c.set_defaults(fn=cmd_check)

    u = sub.add_parser("bump", help="raise the baseline for specific files on purpose")
    u.add_argument("files", nargs="+")
    u.add_argument("--file", default=".comment-baseline.json")
    u.set_defaults(fn=cmd_bump)

    args = p.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()

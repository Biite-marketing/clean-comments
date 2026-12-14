#!/usr/bin/env python3
"""List every change between a snapshot and the working tree that is not a pure comment removal.

Usage:
  check_comment_only_diff.py --before DIR [paths...]   # DIR holds copies of the files as they were
  check_comment_only_diff.py --base REF [paths...]     # compare the working tree with a git ref

With no paths, every file under --before (or every file changed since --base) is checked.
Exit code 0: only comments, blank lines, and trailing comment text were removed.
Exit code 1: something else changed; each suspicious line is printed as file:line.
The check is heuristic. A line it flags is not proof of a code edit, but it must be looked at.
"""
import argparse
import difflib
import os
import subprocess
import sys

LINE_MARKERS = {
    "c": ["//"], "h": ["//"], "cc": ["//"], "cpp": ["//"], "hpp": ["//"], "cs": ["//"],
    "java": ["//"], "kt": ["//"], "kts": ["//"], "scala": ["//"], "swift": ["//"],
    "go": ["//"], "rs": ["//"], "dart": ["//"],
    "js": ["//"], "jsx": ["//"], "mjs": ["//"], "cjs": ["//"], "ts": ["//"], "tsx": ["//"],
    "vue": ["//", "<!--"], "svelte": ["//", "<!--"],
    "py": ["#"], "rb": ["#"], "sh": ["#"], "bash": ["#"], "zsh": ["#"], "pl": ["#"],
    "r": ["#"], "yaml": ["#"], "yml": ["#"], "toml": ["#"], "ex": ["#"], "exs": ["#"],
    "php": ["//", "#"], "sql": ["--"], "lua": ["--"], "hs": ["--"],
    "css": [], "scss": ["//"], "less": ["//"], "html": [], "xml": [],
    "clj": [";"], "lisp": [";"], "el": [";"], "ini": [";", "#"],
}
BLOCKS = {
    "c-like": [("/*", "*/")],
    "markup": [("<!--", "-->")],
    "python": [('"""', '"""'), ("'''", "'''")],
    "lua": [("--[[", "]]")],
    "haskell": [("{-", "-}")],
    "ruby": [("=begin", "=end")],
}
C_LIKE = {"c", "h", "cc", "cpp", "hpp", "cs", "java", "kt", "kts", "scala", "swift", "go", "rs",
          "dart", "js", "jsx", "mjs", "cjs", "ts", "tsx", "php", "css", "scss", "less", "sql",
          "vue", "svelte"}


def blocks_for(ext):
    out = []
    if ext in C_LIKE:
        out += BLOCKS["c-like"]
    if ext in {"html", "xml", "vue", "svelte", "md"}:
        out += BLOCKS["markup"]
    if ext == "py":
        out += BLOCKS["python"]
    if ext == "lua":
        out += BLOCKS["lua"]
    if ext == "hs":
        out += BLOCKS["haskell"]
    if ext == "rb":
        out += BLOCKS["ruby"]
    return out


def comment_lines(lines, ext):
    """Return a set of indexes of lines that are entirely comment (or docstring) text."""
    markers = LINE_MARKERS.get(ext, ["//", "#"])
    blocks = blocks_for(ext)
    result = set()
    open_end = None
    for i, raw in enumerate(lines):
        s = raw.strip()
        if open_end is not None:
            result.add(i)
            if open_end in s:
                open_end = None
            continue
        if not s:
            continue
        if any(s.startswith(m) for m in markers):
            result.add(i)
            continue
        for start, end in blocks:
            if s.startswith(start):
                rest = s[len(start):]
                result.add(i)
                if end not in rest:
                    open_end = end
                break
        else:
            if ext in C_LIKE and (s.startswith("*") and not s.startswith("*=")):
                result.add(i)
    return result


def strip_inline_comment(before, after, ext):
    """True if `after` equals `before` with a trailing comment removed."""
    b, a = before.rstrip(), after.rstrip()
    if not a or not b.startswith(a) or b == a:
        return False
    tail = b[len(a):].lstrip()
    markers = LINE_MARKERS.get(ext, ["//", "#"]) + [s for s, _ in blocks_for(ext)]
    return any(tail.startswith(m) for m in markers)


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()
    except FileNotFoundError:
        return None


def git_show(ref, path):
    r = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, text=True)
    return r.stdout.splitlines() if r.returncode == 0 else None


def check_file(path, before, after):
    issues = []
    if before is None and after is None:
        return issues
    if before is None:
        return [f"{path}: file is new since the snapshot"]
    if after is None:
        return [f"{path}: file was deleted"]
    ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
    comments = comment_lines(before, ext)
    sm = difflib.SequenceMatcher(a=before, b=after, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        old = list(range(i1, i2))
        new = list(range(j1, j2))
        matched_old = set()
        for j in new:
            if not after[j].strip():
                continue
            hit = next((i for i in old if i not in matched_old and strip_inline_comment(before[i], after[j], ext)), None)
            if hit is None:
                issues.append(f"{path}:{j + 1}: added or changed: {after[j].strip()[:100]}")
            else:
                matched_old.add(hit)
        for i in old:
            if i in matched_old or i in comments or not before[i].strip():
                continue
            if any(before[i].rstrip() == after[j].rstrip() for j in new):
                continue
            issues.append(f"{path}:{i + 1} (before): removed non-comment: {before[i].strip()[:100]}")
    return issues


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--before", help="directory with copies of the files as they were, same relative paths")
    g.add_argument("--base", help="git ref to compare the working tree against")
    p.add_argument("paths", nargs="*")
    args = p.parse_args()

    paths = args.paths
    if not paths:
        if args.before:
            paths = [os.path.relpath(os.path.join(d, f), args.before)
                     for d, _, fs in os.walk(args.before) for f in fs]
        else:
            r = subprocess.run(["git", "diff", "--name-only", args.base], capture_output=True, text=True, check=True)
            paths = r.stdout.split()

    expanded = []
    for path in paths:
        if os.path.isdir(path):
            root = os.path.join(args.before, path) if args.before else path
            if args.before:
                expanded += [os.path.relpath(os.path.join(d, f), args.before) for d, _, fs in os.walk(root) for f in fs]
            else:
                r = subprocess.run(["git", "diff", "--name-only", args.base, "--", path], capture_output=True, text=True, check=True)
                expanded += r.stdout.split()
                r = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "--", path], capture_output=True, text=True, check=True)
                expanded += r.stdout.split()
        else:
            expanded.append(path)
    paths = sorted(set(expanded))

    issues = []
    for path in paths:
        before = read(os.path.join(args.before, path)) if args.before else git_show(args.base, path)
        issues += check_file(path, before, read(path))

    if issues:
        print("Changes that are not pure comment removals:")
        print("\n".join(issues))
        sys.exit(1)
    print(f"OK: {len(paths)} file(s) checked, only comments removed.")


if __name__ == "__main__":
    main()

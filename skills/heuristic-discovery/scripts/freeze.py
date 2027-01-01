#!/usr/bin/env python3
"""Create/verify an explicit SHA-256 manifest. Not a security sandbox."""
import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate manifest key: {key}")
        obj[key] = value
    return obj


def record(root: Path, relative: str) -> dict:
    p = Path(relative)
    windows = PureWindowsPath(relative)
    if p.anchor or windows.anchor or ".." in windows.parts or not p.parts:
        raise ValueError(f"Expected a relative path within root: {relative}")
    root = root.resolve()
    local = root / p
    resolved = local.resolve(strict=True)
    if not resolved.is_relative_to(root) or not resolved.is_file():
        raise ValueError(f"Not a regular file within root: {relative}")
    with resolved.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else _digest(f)
    return {"path": p.as_posix(), "size": resolved.stat().st_size, "sha256": digest}


def _digest(f):
    h = hashlib.sha256()
    for block in iter(lambda: f.read(1 << 20), b""):
        h.update(block)
    return h.hexdigest()


def create(root: Path, manifest: Path, files: list[str]) -> dict:
    records = [record(root, p) for p in files]
    paths = [r["path"] for r in records]
    if not paths or len(set(paths)) != len(paths):
        raise ValueError("Supply at least one file, with no duplicate paths")
    if any((root / p).resolve() == manifest.resolve() for p in paths):
        raise ValueError("Manifest cannot include itself")
    data = {"schema": 1, "files": sorted(records, key=lambda r: r["path"])}
    with manifest.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
    return data


def verify(root: Path, manifest: Path) -> dict:
    data = json.loads(manifest.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if (not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != 1
            or not isinstance(data.get("files"), list) or not data["files"]):
        raise ValueError("Invalid manifest schema")
    seen = set()
    for expected in data["files"]:
        if (not isinstance(expected, dict) or set(expected) != {"path", "size", "sha256"}
                or not isinstance(expected["path"], str) or type(expected["size"]) is not int):
            raise ValueError("Invalid file record")
        if expected["path"] in seen:
            raise ValueError(f"Duplicate path: {expected['path']}")
        seen.add(expected["path"])
        actual = record(root, expected["path"])
        if (root / actual["path"]).resolve() == manifest.resolve():
            raise ValueError("Manifest cannot include itself")
        if actual != expected:
            raise ValueError(f"File changed: {expected['path']}")
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for action in ("freeze", "verify"):
        cmd = sub.add_parser(action)
        cmd.add_argument("--root", type=Path, default=Path("."))
        cmd.add_argument("--manifest", type=Path, required=True)
        if action == "freeze":
            cmd.add_argument("files", nargs="+", help="Paths relative to root")
    args = p.parse_args()
    try:
        data = create(args.root, args.manifest, args.files) if args.action == "freeze" else verify(args.root, args.manifest)
    except (ValueError, OSError, TypeError) as exc:
        p.exit(1, f"Manifest check failed: {exc}\n")
    print(f"{args.action}: {len(data['files'])} file(s)")


if __name__ == "__main__":
    main()

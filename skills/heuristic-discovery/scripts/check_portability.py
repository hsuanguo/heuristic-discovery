#!/usr/bin/env python3
"""Check a release manifest in an empty temporary tree. No replay unless explicitly requested."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unicodedata

import check_run
import freeze


# Keep Windows device-name checks consistent across Python versions and hosts.
DEVICES = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"} | {
    stem + suffix for stem in ("COM", "LPT") for suffix in "123456789¹²³"
}


def portable_paths(names):
    """Reject aliases that can collapse into one file on another filesystem."""
    seen = {}
    for name in names:
        parts = name.split("/")
        for i, part in enumerate(parts, 1):
            if (part in ("", ".", "..") or part.casefold() == ".git"
                    or part.endswith((" ", ".")) or part.partition(".")[0].rstrip().upper() in DEVICES
                    or any(ord(c) < 32 or c in '<>:"\\|?*' for c in part)):
                raise ValueError(f"nonportable path: {name}")
            prefix = "/".join(parts[:i])
            key = unicodedata.normalize("NFC", prefix).casefold()
            if seen.setdefault(key, prefix) != prefix:
                raise ValueError(f"path collision: {seen[key]} and {prefix}")


def git_files(root):
    """Index the committed tree without checkout filters, including for a task subdirectory."""
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args])

    prefix = git("rev-parse", "--show-prefix").decode("utf-8").rstrip("\r\n")
    records = git("ls-tree", "-rz", "--full-tree", "HEAD")
    files = {}
    for entry in records.split(b"\0"):
        if not entry:
            continue
        info, path = entry.split(b"\t", 1)
        path = path.decode("utf-8", "surrogateescape")
        mode, _, oid = info.split()
        if path.startswith(prefix) and mode in (b"100644", b"100755"):
            files[path[len(prefix):]] = (oid.decode("ascii"), mode)
    return files


def stage(root, dest, names, git_head):
    portable_paths(names)
    tracked = git_files(root) if git_head else None
    for name in names:
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if git_head:
            if name not in tracked:
                raise ValueError(f"missing regular file in Git HEAD: {name}")
            oid, mode = tracked[name]
            with target.open("xb") as out:
                subprocess.run(["git", "-C", str(root), "cat-file", "blob", oid],
                               stdout=out, check=True)
            if mode == b"100755":
                target.chmod(0o755)
        else:
            src = root / name
            if src.resolve(strict=True) != src or src.is_symlink():
                raise ValueError(f"share regular files instead of links: {name}")
            shutil.copy2(src, target)


def audit(root, manifest, *, git_head=False, ledger=None, run=None, timeout=120):
    root = Path(root).resolve(strict=True)
    portable_paths([manifest] + ([ledger] if ledger is not None else []))
    source = root / manifest
    if source.resolve(strict=True) != source or not source.is_file():
        raise ValueError("expected a regular release manifest within root")
    raw = source.read_bytes()
    frozen = freeze.verify(root, source)
    names = [rec["path"] for rec in frozen["files"]]
    if ledger is not None and ledger not in names:
        raise ValueError("include the ledger in the release manifest")
    with tempfile.TemporaryDirectory(prefix="discovery-") as tmp:
        dest = Path(tmp).resolve()
        stage(root, dest, [*names, manifest], git_head)

        def verify_copy():
            for name in [*names, manifest]:
                file = dest / name
                if file.resolve(strict=True) != file or file.is_symlink() or not file.is_file():
                    raise ValueError(f"expected a regular file in copy: {name}")
            if (dest / manifest).read_bytes() != raw:
                raise ValueError("release manifest bytes changed in copy")
            freeze.verify(dest, dest / manifest)

        verify_copy()
        if ledger is not None:
            with (dest / ledger).open(encoding="utf-8") as lines:
                check_run.check(lines, final=True, evidence_root=dest)
        if run is not None:
            if not run:
                raise ValueError("supply the reviewed executable and arguments after --run")
            env = os.environ.copy()
            for key in ("PYTHONPATH", "PYTHONHOME", "NODE_PATH"):
                env.pop(key, None)
            env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1", PWD=str(dest))
            subprocess.run(run, cwd=dest, env=env, timeout=timeout, check=True)
            verify_copy()
    return len(names)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--manifest", required=True, help="release manifest path relative to root")
    parser.add_argument("--git-head", action="store_true", help="check raw committed bytes against local files")
    parser.add_argument("--ledger", help="check this listed ledger and its root-relative evidence")
    parser.add_argument("--timeout", type=int, default=120, help="replay timeout in seconds")
    parser.add_argument("--run", nargs=argparse.REMAINDER,
                        help="last option, followed by a trusted command. Runs with your permissions.")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("expected a positive timeout")
    try:
        count = audit(**vars(args))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Portability check failed: {exc}\n")
    source = "Git HEAD" if args.git_head else "working files"
    mode = "command succeeded" if args.run else "no command run"
    print(f"Verified {count} listed files from {source} in a clean copy, {mode}.")


if __name__ == "__main__":
    main()

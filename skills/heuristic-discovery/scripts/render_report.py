#!/usr/bin/env python3
"""Build REPORT.pdf locally from a task's REPORT.md and figures. See references/pdf-reports.md."""

import argparse
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import subprocess
import tempfile
from urllib.parse import unquote, urljoin, urlsplit

STYLE = Path(__file__).resolve().parents[1] / "assets" / "report.typ"


def pandoc(source, reader, writer):
    binary = shutil.which("pandoc")
    if not binary:
        try:
            import pypandoc
        except ImportError as exc:
            raise RuntimeError("Install Pandoc or the optional pypandoc-binary package.") from exc
        binary = pypandoc.get_pandoc_path()
    command = [binary, "--sandbox", "--fail-if-warnings", "--wrap=none",
               "--from", reader, "--to", writer]
    result = subprocess.run(command, input=source, capture_output=True, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"Pandoc exited with {result.returncode}")
    return result.stdout


def prepare(node, root, base_url):
    """Keep images local. Resolve document links separately from image sources."""
    if isinstance(node, list):
        for child in node:
            prepare(child, root, base_url)
    elif isinstance(node, dict):
        kind = node.get("t")
        if kind == "Table":
            # The Typst writer otherwise inherits centered alignment for long prose.
            for alignment, _ in node["c"][2]:
                if alignment["t"] == "AlignDefault":
                    alignment["t"] = "AlignLeft"
        elif kind in ("Image", "Link"):
            attr, _, target = node["c"]
            url = urlsplit(target[0])
            if kind == "Image":
                path = Path(unquote(url.path))
                if (url.scheme or url.netloc or path.anchor or not path.parts
                        or PureWindowsPath(unquote(url.path)).anchor):
                    raise ValueError(f"Use a task-local figure: {target[0]}")
                image = (root / path).resolve()
                if not image.is_relative_to(root) or not image.is_file():
                    raise ValueError(f"Missing or out-of-task figure: {target[0]}")
                target[0] = image.relative_to(root).as_posix()
                attr[2].append(["width", "100%"])
            elif (url.username is not None or url.scheme == "file"
                  or PureWindowsPath(unquote(target[0])).drive
                  or (not url.scheme and (url.netloc or
                      PurePosixPath(unquote(url.path)).anchor or
                      PureWindowsPath(unquote(url.path)).anchor))):
                raise ValueError("Remove credentials and local file paths from document links")
            elif base_url and not (url.scheme or url.netloc or target[0].startswith("#")):
                target[0] = urljoin(base_url, target[0])
        for child in node.values():
            prepare(child, root, base_url)


def render(root, base_url):
    try:
        import typst
    except ImportError as exc:
        raise RuntimeError("Install the optional typst Python package to render PDFs.") from exc

    markdown = (root / "REPORT.md").read_text(encoding="utf-8-sig")
    if not markdown.strip():
        raise ValueError("REPORT.md is empty")
    document = json.loads(pandoc(markdown, "gfm-raw_html-yaml_metadata_block", "json"))
    prepare(document["blocks"], root, base_url)
    style = STYLE.read_text(encoding="utf-8")
    for block in document["blocks"]:
        if block["t"] == "Header" and block["c"][0] == 1:
            title = pandoc(json.dumps({**document, "blocks": [block]}), "json", "plain").strip()
            style += f"\n#set document(title: {json.dumps(title, ensure_ascii=False)})"
            break
    source = style + "\n" + pandoc(json.dumps(document), "json", "typst")
    try:
        pdf, warnings = typst.compile_with_warnings(source.encode(), root=str(root), timestamp=0)
    except typst.TypstError as exc:
        raise RuntimeError(exc.diagnostic) from exc
    if warnings:
        raise RuntimeError("\n".join(str(w) for w in warnings))
    if not pdf.startswith(b"%PDF-") or not pdf.rstrip().endswith(b"%%EOF"):
        raise ValueError("The renderer returned an incomplete PDF")
    return pdf


def build(directory, base_url=None, replace=False):
    root = directory.resolve(strict=True)
    output = root / "REPORT.pdf"
    if output.is_symlink():
        raise ValueError("Refusing to write through a REPORT.pdf symlink")
    if output.exists() and not replace:
        raise FileExistsError("REPORT.pdf already exists. Use --replace for a generated copy.")
    if base_url:
        url = urlsplit(base_url)
        if (url.scheme not in {"https", "http"} or not url.hostname or url.username is not None
                or url.query or url.fragment):
            raise ValueError("--base-url must be an HTTP(S) directory URL without credentials, query or fragment")
        base_url = base_url.rstrip("/") + "/"
    pdf = render(root, base_url)
    if replace:
        with tempfile.TemporaryDirectory(dir=root) as temporary:
            staged = Path(temporary) / output.name
            staged.write_bytes(pdf)
            staged.replace(output)
    else:
        with output.open("xb") as stream:
            stream.write(pdf)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="?", type=Path, default=Path("."),
                        help="Directory containing REPORT.md (default: current directory)")
    parser.add_argument("--base-url", help="Published task directory URL for relative links")
    parser.add_argument("--replace", action="store_true", help="Replace a previously generated PDF")
    args = parser.parse_args()
    try:
        output = build(args.task, args.base_url, args.replace)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"PDF export failed: {exc}\n")
    print(f"Created {output} ({output.stat().st_size:,} bytes). Check the rendered pages.")


if __name__ == "__main__":
    main()

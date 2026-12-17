"""Compile a staged TeX source directory in an isolated runner."""
import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile


def fail(code, **details):
    print(json.dumps({"error": code, **details}), file=sys.stderr)
    raise SystemExit(1)


def stage(source, work):
    total = 0
    for index, path in enumerate(source.rglob("*")):
        if index >= 512:
            fail("too_many_files")
        if path.is_symlink():
            fail("invalid_file")
        if path.is_dir():
            continue
        if not path.is_file():
            fail("invalid_file")
        if path.suffix.lower() not in {
            ".tex", ".cls", ".sty", ".def", ".cfg", ".png", ".jpg", ".jpeg", ".pdf"
        }:
            continue
        total += path.stat().st_size
        if total > 32 * 1024 * 1024:
            fail("input_too_large")
        target = work / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(path.read_bytes())


def compile_pdf(source, entry, work):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*\.tex", entry):
        fail("invalid_entrypoint")
    stage(source, work)
    if not (work / entry).is_file():
        fail("missing_entrypoint")
    pdf = work / Path(entry).with_suffix(".pdf")
    if pdf.exists():
        fail("output_conflict")
    env = dict(PATH=os.environ["PATH"], HOME=str(work), TMPDIR=str(work),
               LANG="C.UTF-8", TEXINPUTS=".//:", openin_any="p", openout_any="p",
               shell_escape="f")
    command = ["latexmk", "-norc", "-xelatex", "-halt-on-error",
               "-file-line-error", "-interaction=nonstopmode",
               "-xelatex=xelatex -no-shell-escape %O %S", entry]
    proc = subprocess.Popen(command, cwd=work, env=env, start_new_session=True,
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    try:
        status = proc.wait(timeout=60)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()
        fail("timeout")
    if status or not pdf.is_file():
        log = pdf.with_suffix(".log")
        if log.is_file():
            with log.open("rb") as stream:
                data = stream.read(1024 * 1024).decode(errors="replace")
            match = re.search(r"^\.?/?" + re.escape(entry) + r":(\d+):", data, re.M)
            if match:
                fail("compilation_failed", file=entry, line=int(match[1]))
        fail("compilation_failed")
    if pdf.stat().st_size > 32 * 1024 * 1024:
        fail("output_too_large")
    data = pdf.read_bytes()
    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        fail("invalid_pdf")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entry", nargs="?", default="main.tex")
    args, unknown = parser.parse_known_args()
    if unknown:
        fail("invalid_entrypoint")
    with tempfile.TemporaryDirectory() as directory:
        data = compile_pdf(Path.cwd(), args.entry, Path(directory))
    sys.stdout.buffer.write(data)


if __name__ == "__main__":
    main()

"""Exports every language's full PDF of a talk through PowerPoint (macOS only).

Usage: python scripts/export-pdfs.py <talk folder> [language ...]
Example: python scripts/export-pdfs.py talks/solving-problems-with-an-ai-agent

For each language (all of them by default, from attendee-pages.json) it
builds the PPTX with scripts/build.py, has Microsoft PowerPoint save it as
PDF, records the fingerprint of the sources in the PDF and writes it to
<talk>/pdf/<language>/<talk>.pdf. Commit the PDFs afterwards: CI cannot run
PowerPoint, so it checks each committed PDF against its sources instead.

PowerPoint is sandboxed: each PPTX is copied into its container (no "grant
access" prompt) and loaded with macOS `open`, since an AppleScript `open`
hangs; the save as PDF goes through AppleScript. Only the presentations this
command opens are closed, and PowerPoint is never quit.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import build

APP = "Microsoft PowerPoint"
CONTAINER = Path.home() / "Library/Containers/com.microsoft.Powerpoint/Data"
OPEN_TIMEOUT = 180  # seconds; a cold start took about 35


def osascript(*lines, timeout=60):
    script = [f"with timeout of {timeout} seconds", f'tell application "{APP}"', *lines, "end tell", "end timeout"]
    args = [part for line in script for part in ("-e", line)]
    result = subprocess.run(["osascript", *args], capture_output=True, text=True, timeout=timeout + 10)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()


def quoted(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def opened_as(pptx):
    """The full name PowerPoint gives pptx once it is open, else None."""
    out = osascript(
        "set found to {}",
        "repeat with p in presentations",
        "set end of found to (full name of p as text)",
        "end repeat",
        "set AppleScript's text item delimiters to linefeed",
        "found as text",
        timeout=10,
    )
    for name in out.splitlines():
        # PowerPoint may report a POSIX path or an HFS one ("Disk:Users:...").
        if name == str(pptx) or name.replace(":", "/").endswith(str(pptx)):
            return name
    return None


def export(pptx, pdf):
    """Has PowerPoint save pptx (inside its container) as pdf, then closes it."""
    subprocess.run(["open", "-a", APP, str(pptx)], check=True)
    deadline = time.monotonic() + OPEN_TIMEOUT
    while True:
        try:
            name = opened_as(pptx)
            if name:
                break
        except (RuntimeError, subprocess.TimeoutExpired):
            pass  # PowerPoint is starting, or busy
        if time.monotonic() > deadline:
            sys.exit(f"PowerPoint did not open {pptx} within {OPEN_TIMEOUT} s; "
                     "close any dialog left open in PowerPoint and run again")
        time.sleep(2)
    match = f"(first presentation whose full name is {quoted(name)})"
    try:
        osascript(f"save {match} in POSIX file {quoted(str(pdf))} as save as PDF", timeout=300)
    finally:
        try:
            osascript(f"close {match} saving no", timeout=30)
        except (RuntimeError, subprocess.TimeoutExpired) as error:
            print(f"  could not close {pptx.name} in PowerPoint ({error}); close it by hand", file=sys.stderr)
    for _ in range(30):  # PowerPoint may still be writing
        if pdf.is_file() and pdf.stat().st_size:
            return
        time.sleep(1)
    sys.exit(f"PowerPoint did not write {pdf}")


def main():
    if len(sys.argv) < 2 or sys.platform != "darwin":
        sys.exit(__doc__)
    talk = Path(sys.argv[1]).resolve()
    langs = sys.argv[2:] or build.languages(talk)
    CONTAINER.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="talks-export-", dir=CONTAINER))
    try:
        for lang in langs:
            print(f"{lang}: building the PPTX")
            pptx = build.build(talk, lang, work / lang)
            pdf = pptx.with_suffix(".pdf")
            print(f"{lang}: exporting through PowerPoint")
            export(pptx, pdf)
            build.record_fingerprint(pdf, build.fingerprint(talk, lang))
            target = build.pdf_path(talk, lang)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(pdf, target)
            print(f"{lang}: {target}")
    except build.MissingTranslations as error:
        sys.exit(str(error))
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()

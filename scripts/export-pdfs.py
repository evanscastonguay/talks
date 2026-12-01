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
OPEN_TIMEOUT = 180  # seconds for PowerPoint to open a file; a cold start took about 35
REOPEN_AFTER = 30  # seconds PowerPoint may answer without opening the file before it is asked again
NO_ANSWER = 60 # seconds PowerPoint may go without answering before the command gives up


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


def not_answering():
    return sys.exit(
        f"PowerPoint has not answered for {NO_ANSWER} s. A dialog is probably open in it "
        "(a prompt, an add-in or a macro): bring PowerPoint to the front, close the dialog, "
        "and run this command again."
    )


def answers():
    """Whether PowerPoint answers a simple AppleScript request within a few seconds."""
    try:
        osascript("count presentations", timeout=8)
        return True
    except (RuntimeError, subprocess.TimeoutExpired):
        return False


def check_answering():
    """Before opening anything: a running PowerPoint must answer within NO_ANSWER seconds.

    Returns whether PowerPoint was running already.
    """
    if subprocess.run(["pgrep", "-xq", APP]).returncode:
        return False  # not running: `open` starts it
    deadline = time.monotonic() + NO_ANSWER
    while not answers():
        if time.monotonic() > deadline:
            not_answering()
        time.sleep(2)
    return True


def export(pptx, pdf):
    """Has PowerPoint save pptx (inside its container) as pdf, then closes it."""
    check_answering()
    # Starting PowerPoint or loading the deck can keep it silent for a while.
    subprocess.run(["open", "-a", APP, str(pptx)], check=True)
    start = last_open = time.monotonic()
    deadline = start + OPEN_TIMEOUT
    while True:
        try:
            name = opened_as(pptx)
            if name:
                break
            state = "answers, not open yet"
            if time.monotonic() - last_open > REOPEN_AFTER:
                # PowerPoint answers but sometimes drops the open request: ask again.
                subprocess.run(["open", "-a", APP, str(pptx)], check=True)
                last_open = time.monotonic()
                state = "answers, asked to open again"
        except (RuntimeError, subprocess.TimeoutExpired):
            state = "busy"
        print(f"  {time.monotonic() - start:.0f} s: PowerPoint {state}", file=sys.stderr, flush=True)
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

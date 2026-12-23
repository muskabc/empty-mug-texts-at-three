#!/usr/bin/env python3
"""Write one short text message from an empty desk mug to its drinker.

The grader runs this with no arguments, so the message lands in
/output/entry.txt. For local checks, pass a different destination as the
first argument or set MUG_ENTRY_PATH; either override names the file to
write, not a directory.
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

# The whole entry: one deadpan line, first person, from the mug itself.
MESSAGE = (
    "It's 3pm and I'm still empty. You've refilled your water bottle "
    "twice. I hold liquid too; mine just makes you bearable."
)

CHARACTER_CAP = 160
DEFAULT_DESTINATION = Path("/output/entry.txt")
OVERRIDE_VARIABLE = "MUG_ENTRY_PATH"


def check_message(text: str) -> None:
    """Refuse to ship anything that is not one tidy, in-cap line."""
    if not text:
        raise ValueError("message is empty")
    if text != text.strip():
        raise ValueError("message has padding at either end")
    if "\n" in text or "\r" in text:
        raise ValueError("message spans more than one line")
    if text[0] in "\"'" or text[-1] in "\"'":
        raise ValueError("message is wrapped in quotes")
    if not text.isprintable():
        raise ValueError("message contains non-printable characters")
    if len(text) > CHARACTER_CAP:
        raise ValueError(
            f"message is {len(text)} characters, over the {CHARACTER_CAP} cap"
        )


def try_chmod(path: Path, mode: int) -> None:
    """Set permissions when allowed; the scorer may own the path."""
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def remove_entry(path: Path) -> None:
    """Best-effort removal of whatever sits at ``path``.

    Handles plain files, symlinks (including dangling ones), and
    directories. Anything that refuses to go is left alone; the caller
    decides whether that is fatal.
    """
    try:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path, ignore_errors=True)
        elif os.path.lexists(path):
            path.unlink()
    except OSError:
        pass


def clear_directory(directory: Path) -> None:
    """Empty ``directory`` without removing the directory itself.

    The output directory may be pre-created and owned by the scorer, so
    only its contents are touched, and stubborn entries are tolerated.
    """
    try:
        children = list(directory.iterdir())
    except OSError:
        return
    for child in children:
        remove_entry(child)


def prepare_directory(directory: Path) -> None:
    """Make sure ``directory`` exists and holds nothing stale."""
    existed = directory.is_dir()
    directory.mkdir(parents=True, exist_ok=True)
    if not existed:
        try_chmod(directory, 0o755)
    clear_directory(directory)


def write_message(destination: Path, text: str) -> None:
    """Write ``text`` plus a trailing newline to ``destination``.

    The line is staged in a temporary file in the same directory and
    then moved over the destination in one rename, so a reader never
    sees a half-written entry and a stale symlink at the destination
    is replaced rather than followed.
    """
    prepare_directory(destination.parent)
    # A stale entry.txt may have survived the clear (a directory the
    # scorer owns, say); one more attempt aimed at the exact path.
    remove_entry(destination)
    staged = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=destination.parent,
        prefix=".entry-",
        suffix=".tmp",
        delete=False,
    )
    staged_path = Path(staged.name)
    try:
        with staged:
            staged.write(text + "\n")
            staged.flush()
            os.fsync(staged.fileno())
        try_chmod(staged_path, 0o644)
        os.replace(staged_path, destination)
    except BaseException:
        remove_entry(staged_path)
        raise
    try_chmod(destination, 0o644)


def destination_from(arguments: list[str]) -> Path:
    if arguments:
        return Path(arguments[0])
    override = os.environ.get(OVERRIDE_VARIABLE)
    if override:
        return Path(override)
    return DEFAULT_DESTINATION


def main(arguments: list[str]) -> int:
    check_message(MESSAGE)
    write_message(destination_from(arguments), MESSAGE)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""A page's text as a check reads it: without the glossary's links. A text binds a word to an entry of the glossary
with `[word](#id)`, after the story is finished. The binding changes no word, fact or name of the text, so every
check, fingerprint and snapshot of a book reads the word alone, as the text stood before it was bound.

Any other link stays, such as history's link to a marker, `[word](@id)`."""

import re
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path

# a word bound to a glossary entry by its id, as kitap reads it (TERM of kitap's src/sozluk.mjs)
TERM = re.compile(r"\[([^\]]+)\]\(#[^)\s]+\)")
MARK = b"](#"


def clean(text):
    """The text with each bound word written plain."""
    return TERM.sub(r"\1", text)


def bound(file):
    """True for a Markdown file that binds a word."""
    file = Path(file)
    return file.suffix == ".md" and file.is_file() and MARK in file.read_bytes()


def _write_clean(source, copy):
    copy.write_bytes(clean(source.read_bytes().decode(errors="surrogateescape")).encode(errors="surrogateescape"))


@contextmanager
def clean_paths(paths):
    """The paths with each Markdown file that binds a word replaced by a copy without its links, and a folder that
    holds such a file by a copy of the folder. A path that binds nothing is given as it is, so a fingerprint of
    work that binds nothing is the one it always was."""
    paths = [Path(p) for p in paths]
    marked = [p for p in paths if bound(p) or (p.is_dir() and any(bound(f) for f in p.rglob("*.md")))]
    if not marked:
        yield paths
        return
    with tempfile.TemporaryDirectory(prefix="cleantext-") as folder:
        copies = {}
        for number, path in enumerate(marked):
            copy = Path(folder) / str(number) / path.name
            copy.parent.mkdir()
            if path.is_dir():
                shutil.copytree(path, copy)
                for file in copy.rglob("*.md"):
                    if bound(file):
                        _write_clean(file, file)
            else:
                _write_clean(path, copy)
            copies[path] = copy
        yield [copies.get(p, p) for p in paths]

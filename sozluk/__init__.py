"""Sözlük, the glossary of a story of a book that kitap builds.

kitap shows a glossary: a text binds a word to an entry with `[word](#id)`, and the entries are folders of the book,
`content/shared/glossary/<id>/`. This package makes one, of a story that is finished: the list of its terms, their
entries and bindings, the entries' images and their review, as Winslow tasks a book's own workflow takes up
(sozluk.tasks), with the instructions of their agents (sozluk/agents/).

Nothing here knows one book from another. Every path is read from the story's folder, `content/<story>/`."""

from pathlib import Path

AGENTS = Path(__file__).parent / "agents"

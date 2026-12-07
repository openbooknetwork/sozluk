# sozluk

The glossary of a story of an Open Book Network book, made by agents once the story is finished.

[kitap](../kitap) shows a glossary: a page's text binds a word to an entry with `[word](#id)`, a click opens the
entry beside the text, and a story's last item is the list of every entry its texts bind. This package makes one.
It holds what every book shares:

- **the tasks**, as abstract [Winslow](https://winslow-workflow.org) tasks a book's own workflow takes up
  (`sozluk.tasks`): pick the terms, write the entries and bind their words, find the entries' images, review all
  three, and name each image;
- **the checks** of each task's work, read from the story's folder (`sozluk.glossary`);
- **the clean text** a book's linters and fingerprints read, a text without its glossary links
  (`sozluk.cleantext`), so that binding a word in a finished story opens no review of it again;
- **the instructions** of the agents (`sozluk/agents/`).

A book has one glossary, `content/shared/glossary/`, which all of its stories bind. Books share none.

## The pipeline

It runs after a story is whole, and is no step of making one.

| task | agent | it makes |
|---|---|---|
| `pick-terms` | `glossary-picker` | `content/<story>/.plan/glossary/terms.yaml`: each term, its one page, its word |
| `write-entries` | `glossary-writer` | an entry folder for each new term, and the word bound in its page's text |
| `find-entry-images` | `glossary-image-finder` | `.plan/glossary/images.yaml`: an image for each `@image` name of an entry |
| `review-entries` | `glossary-reviewer` | a review of the two above; it fixes what it finds |
| `place-entry-images` | Winslow itself | `content/shared/glossary/images.yaml`, which gives each name its image |

Then, for each language and outside Winslow, a `glossary-translator` and a `glossary-translation-reviewer`.

kitap's build holds the limits: three bound words on a page, an entry bound once on a page and on one page of a
story.

## In a book

1. Add the package to the book's `pyproject.toml`.
2. Copy `book/workflows/glossary/` and `book/.claude/agents/` into the book.
3. Where the book's other workflows start from a base of its own, name that base in the place of `BookTask` in
   `workflows/glossary/tasks/glossary/tasks.py`. The base gives `story`, the story's folder.
4. Write the book's own rules, where it has any: `agents/glossary.md`, and a markdown file beside the tasks named
   after a task, `pick_terms.md` for `pick-terms`. Each task's signal names sozluk's file under `instructions` and
   the book's under `book_instructions`, and the book's comes first where they differ.

What a book does its own way it overrides on its tasks: `entries_kind`, for its check command and its
fingerprints, `content_types` and `accepts_change`, for how a reviewer's fix is typed, `review_files`, for what a
reviewer's signal names.

`uv run python -m sozluk agents` prints the folder of the shared instructions, for an agent that is dispatched
outside a task.

## Tests

    uv run pytest

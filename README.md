# Sozluk

The agents and checks that make the glossary of a finished story in an Open Book Network book.

[kitap](https://github.com/openbooknetwork/kitap) shows a glossary. A page's text binds a word to an entry with
`[word](#id)`, a click opens the entry beside the text, and the story ends with a list of every entry its texts
bind. Sozluk makes the entries. It holds what every book shares:

- **The tasks** (`sozluk.tasks`), as abstract [Winslow](https://winslow-workflow.org) tasks that a book's own
  workflow takes up. [The pipeline](#the-pipeline) lists them.
- **The checks** of each task's work (`sozluk.glossary`, and `sozluk.people` for the entries about people), read
  from the story's folder.
- **The clean text** (`sozluk.cleantext`): a text without its glossary links. A book's linters and fingerprints
  read it, so binding a word in a finished story opens no new review of the story.
- **The instructions** of the agents (`sozluk/agents/`).

A book has one glossary, `content/shared/glossary/`, which all of its stories bind. Books share none.

## The pipeline

It runs after a story is finished. It is no step of making one.

| Task | Agent | It makes |
|---|---|---|
| `pick-terms` | `glossary-picker` | `content/<story>/.plan/glossary/terms.yaml`: each term, its one page, its word |
| `write-entries` | `glossary-writer` | an entry folder for each new term, and the word bound in its page's text |
| `find-entry-images` | `glossary-image-finder` | `.plan/glossary/images.yaml`: an image for each `@image` name of an entry |
| `review-entries` | `glossary-reviewer` | a review of the two above; it fixes what it finds |
| `place-entry-images` | Winslow itself | `content/shared/glossary/images.yaml`, which gives each name its image |

kitap's build holds the limits: a page binds three words at most, and a story binds an entry once, on one page.

### The people

A story's glossary has a second chain, for the few people the story rests on. A person's entry is another kind
of entry (`kind: person` in its `entry.yaml`): it tells why the person matters and then the life once, in order of
time, which a term's entry must not.

| Task | Agent | It makes | Its check counts |
|---|---|---|---|
| `pick-people` | `people-picker` | `.plan/glossary/people.yaml`: each person, the one page that binds the name, the word | five people at most; two on a page at most; the word on its page outside every link; an answer for each earlier page that writes the name; a later page that writes it too |
| `review-people-list` | `people-reviewer` | a review of the list alone | |
| `name-people` | `people-namer` | `.plan/glossary/people-names.yaml`: each person's id, title, other names, identifier, new or existing | a line for each picked person; each source a file of the book and a quote that stands in it; one identifier, one entry; an answer for each entry of the same name |
| `review-people-names` | `people-name-reviewer` | a review of the names, before anything is written | |
| `write-people` | `people-writer` | an entry folder for each new person, and each name bound in its page's text | the fields of `entry.yaml`; five paragraphs at most, no heading and no comment, 400 words; two `@image` lines at most; each person bound once, on the list's page; kitap's check |
| `find-person-images` | `people-image-finder` | `.plan/glossary/people-images.yaml`: an image of the book, or `none`, for each `@image` name of a new person | each name listed; each image a folder of the book's shared images with its file, caption and credit |
| `review-people` | `people-reviewer` | a review of the two above; it fixes what it finds | |
| `place-person-images` | Winslow itself | the people's names in `content/shared/glossary/images.yaml` | |
| `retire-people-translations` | Winslow itself | takes away, after a copy, the translation of each of the story's own entries that the writer wrote again | no such translation is left |

- **A run names its chains.** The workflow's option `kinds` takes `terms`, `people` or both, and has no default.
  The tasks of a chain that is not named are no part of the run: a story gets its people with no list of terms,
  and the other way round.
- **Each step waits for the review before it,** as the work stands: no name is looked up for a list that did
  not pass, and no entry is written for a name that did not pass.
- **The people come after the terms.** The people's writer waits until the story's terms are finished, where the
  run makes them or the story has a list of them: two agents never write one page's text.
- **One entry for a person, in the whole book.** The names file says for each person whether the book has the
  entry already. What tells one person from another is the identifier and never a name. A second story binds
  the entry, adds its own name for the person under `also`, and changes nothing else of it. An entry belongs to
  the story whose names file gives its id as `new`.
- **An empty list is a whole list.** A story that rests on no one person costs one picker and one review.
- **`none` shows its search.** The finder's list gives each `none` three kinds of search under `tried`, and
  `moved: true` for a picture the story held already, whose caption nobody changes in a run.
- **The namer's sources are fetched, not committed.** In another checkout `name-people` blocks with the line
  that fetches them, and asks no namer.
- **The name in another language** is no part of this chain: the translation finds it.
- `uv run python -m sozluk people <story>` prints the people as their names are settled.

## The translation

A glossary is translated in the book's one workflow `translation`, beside the story's pages, on the tasks of
[lisan](https://github.com/openbooknetwork/lisan) (`sozluk.translation`). kitap's stamp of a story stamps the
story and every entry it shows in one run, so one stamp waits for the review of the pages and for the review of
the entries.

| Task, one for a language | Agent | It makes |
|---|---|---|
| `find-entry-terms` | `glossary-name-finder` | a key in `i18n/terms/<lang>.yaml` for each entry of the story: the term the language uses, from its sources |
| `translate-entries-cloudflare` | Winslow itself | each entry's text, by a model of Cloudflare under the day's budget |
| `finish-entries-claude` | `glossary-translator` | the titles and sources of those entries, and each term's word bound in its translated page |
| `translate-entries-claude` | `glossary-translator` | all of the above, where an agent writes the texts |
| `review-entries-translation` | `glossary-translation-reviewer` | a review of it; it fixes what it finds |

Which of the first three is part of a run follows from its source, `cloudflare` or `claude`. A model translates
text and nothing else: a title is a term found in sources, and a binding is the choice of a word. None of the
tasks is part of a run while the story has neither `.plan/glossary/terms.yaml` nor the names of its people,
`.plan/glossary/people-names.yaml`.

- **The unit** is `GlossaryEntries`: the entries of the story's list of terms and of its people, read alike. An entry's stamps, and the record
  of what a model wrote of it, lie in the entry's own folder, so a second story that binds the entry sees whether
  its translation was reviewed.
- **A term comes first.** `i18n/terms/<lang>.yaml` gives the term a language uses for each entry, by the entry's
  id, with `name`, `status` and `sources`. The task `find-entry-terms` asks an agent for the key of each entry
  that has none, before any entry is drafted or translated: no hand step finds terms. Its check counts that
  every entry has a key, that each status is `sourced`, `single` or `unsourced`, that a `sourced` term has two
  sources and a `single` one has one, each a file of its own with a quote, and that each quote writes the term
  or a form listed under `forms`. A book holds the quotes against their files with a check of its own. A file
  that cannot be read is a line of the finder's task, and never an error: the finder mends it.
- **The reviewer reads each term.** The finder is a producer of the glossary's review, with either source. The
  reviewer reads each quote in its file and each `unsourced` answer, and fails the finder for a term that is
  wrong: that costs no call to a model. The terms file is the finder's alone. An entry's title is the term
  letter for letter, so a term that is put right asks the glossary's translator for the title and the text
  again.
- **A term that is not found** is written `unsourced`. Its entry is held back: nobody translates it, it stops
  nothing else, and kitap shows the entry whole in English in that language. So is an entry whose term has any
  other status than `sourced` or `single`. Where every entry of a story is held back, the glossary's
  translator is not started, and its reviewer still reads the answers before the stamp.
  `uv run python -m sozluk held <story> <lang>` lists the entries a run would hold back.
- **With a model as the source** the finder is not paid for on a day the draft cannot follow: it waits until
  the day's figure is read, until the pages of its language are drafted, and until every entry it would free
  fits what is left of the day, each by its ceiling; and after a stop it does not start. While it works, no
  later language of the run starts. The unit says which entries wait (`awaited`), and the gates are lisan's.
- **A person** is found as a term is: the finder writes the name the language's works head the person with, and
  under `short` the form the language uses for the name alone, which a quote writes too. The entry's catalogue
  holds the title and the three strings of the fixed line, `entry.born`, `entry.died` and `entry.role`. 
- **The person's own form of the name** is `native` in `entry.yaml`, `{text, lang}` or `none`
  (`sozluk/native.py`). It is no string of an entry: no catalogue has a key for it, and no translated text
  writes it in parentheses. kitap shows it beside the title.
- **A person's entry whose English changed in a run** loses its old translation (`sozluk/retire.py`). When
  the writer's task of a session asks the writer for work, or the people's review is open, it notes the
  English of each entry the story made, with the id of the session, in `.cache/sozluk/asked/<story>.yaml`
  (git does not hold it). `retire-people-translations`, Winslow's own work, then takes away what belongs to an
  English that differs from that note: for a text, `text/<lang>.md` of every language, its stamp and a model's
  draft line; for a title, `born`, `died` or `role`, the key of each catalogue and its stamp. So a change by
  the writer and one by the reviewer both retire, each with its line. The note goes when the writer's task
  and the review have passed. A note of another session is never acted on: it is dropped, with a line that
  names each entry whose English differs from it. A text is compared as kitap stamps it, so other line breaks
  retire nothing; an `entry.yaml` that cannot be read retires nothing. Every copy goes first to
  `.cache/sozluk/retired/<time>/` and is read back, then `plan.txt` is written, and only then a file goes,
  with its line printed and added to `retired.txt` at that moment. No stamp is read, so a change by hand
  between runs or a new kitap retires nothing. The writer's check waits for it, since the book's check reads
  every language. The next run of the translation writes what is missing; a key that was taken away makes the
  language not settled, and the English fixed line is part of the review's fingerprint.
- **An `unsourced` term names what was tried:** at least two searches under `tried`.
- **A caption is a string of the entry that shows it.** The catalogue of each image an entry of the run shows,
  `content/shared/images/<image>/i18n/<lang>.yaml`, is asked for with the entry.
- **A story that was stamped before it had a glossary** is run again with the same command. Its pages are
  settled: no translator of the pages starts, the one change of a page is the link of a binding, and the
  entries are found, written, reviewed and stamped.
- **A term left unbound.** Where a translated sentence has no word for the thing, the agent writes the term and
  the reason into `content/<story>/.plan/glossary/unbound.yaml`. No check asks for that binding again. A line
  with no reason is no decision, and the binding is asked for.
- **The glossary is made first.** A term of the list with no English entry, or a list that cannot be read,
  refuses the run at its start, before any call.
- **When the day's budget is used up** the run stops, for the pages and for the glossary, and no agent takes the
  model's work over.

## In a book

1. Add the package to the book's `pyproject.toml`.
2. Copy `book/workflows/glossary/` and `book/.claude/agents/` into the book. The people's tasks are in
   `workflows/glossary/tasks/people/`: a book with no entries about people leaves that folder out, and the
   option `kinds` with it.
   For the translation, copy `book/workflows/translation/` too: it is lisan's starter with the glossary's tasks
   added, and takes its place. The book needs lisan's role files and its command beside it.
3. Where the book's other workflows start from a base of its own, name that base in the place of `BookTask` in
   `workflows/glossary/tasks/glossary/tasks.py`. The base gives `story`, the story's folder.
4. Write the book's own rules, where it has any: `agents/glossary.md`, `agents/people.md` for the people, and a markdown file beside the tasks named
   after a task, `pick_terms.md` for `pick-terms`. Each task's signal names sozluk's file under `instructions` and
   the book's under `book_instructions`, and the book's comes first where they differ.

What a book does its own way it overrides on its tasks: `entries_kind`, for its check command and its
fingerprints, `names_kind` for the people (its own list of people, and how a quote is held against its file),
`content_types` and `accepts_change`, for how a reviewer's fix is typed, `review_files`, for what a
reviewer's signal names.

`uv run python -m sozluk agents` prints the folder of the shared instructions, for an agent that is dispatched
outside a task.

## Tests

    uv run pytest

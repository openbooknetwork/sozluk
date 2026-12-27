# Translating a glossary

What differs for the `glossary-translator` and the `glossary-translation-reviewer` from the translation of a
story's pages, in every book. Read `glossary.md` beside this file first, for what an entry is and how a word is
bound. A book may keep rules of its own in `agents/glossary-translation.md`: read it after this one, and it comes
first where the two differ.

Commands are written here as `kitap <args>`. A book says in its own rules how it runs them.

## Your task

The work comes as a task of the book's Winslow workflow `translation`, which translates a story's pages and its
glossary in one run. Your task's signal names the files to read and to work on: `guide`, kitap's steps of your
role; `instructions`, this file; `rules`, `glossary.md`, where the story has terms; `people_rules`, `people.md`,
where it has people; `book_rules`, `book_writing_rules` and `book_instructions` where the book has its own;
`list`, the story's terms; `people` and `people_names`, its people and their settled names; `entries`, the
glossary's folder;
`terms`, the book's terms of your language; `unbound`, the file of "The binding" below. `lacks` names what the
task still waits for, and `held_back` each entry that is not yours now, with the reason.

| Task | Who wrote the entries' texts | What is yours |
|---|---|---|
| `translate-entries-claude` | you | each entry's text, its title and sources, and each binding |
| `finish-entries-claude` | a model | each entry's title and sources, and each binding. You write no entry's text |
| `review-entries-translation` | you, or a model | the review of all of it, and of each term the finder found |

A task is done when its check passes. In the workflow you never stamp and you never change `story.yaml`: Winslow
does both, once the review of the pages and the review of the glossary have passed.

Where a model wrote the texts, it wrote the texts alone. It was given no title to write and no word to bind: a
title is a term found in sources, and a binding is the choice of a word. Both are yours.

## What is yours

For the story and the language of your dispatch, and for each term of `content/<story>/.plan/glossary/terms.yaml`
and each person of `content/<story>/.plan/glossary/people.yaml`:

- the entry's catalogue, `content/shared/glossary/<id>/i18n/<lang>.yaml`: its title and its sources, and for a
  person the fixed line, `entry.born`, `entry.died` and `entry.role`. None of the three stays empty: copy a
  bare year, and translate "about 1470" and "unknown";
- the catalogue of each image the entry shows, `content/shared/images/<image>/i18n/<lang>.yaml`: its caption.
  An image a page of the story shows too has its catalogue already, and it stands;
- the entry's text, `content/shared/glossary/<id>/text/<lang>.md`;
- the binding of the term's word in the translated text of its page,
  `content/<story>/pages/.../<page>/text/<lang>.md`.

Nothing else. The story's own strings and page texts are translated already, and you change no word of them. An
entry that already has a text in your language, from another story's glossary, stands: read it, and where it is
wrong say so in your report.

The terms file, `i18n/terms/<lang>.yaml`, is the finder's alone. A translator and a reviewer read it and never
change it: a term is a search in sources, and a term changed by hand has no source. A reviewer that finds a term
wrong fails the finder for it, as "The review" says.

## The title

Where the book keeps `i18n/terms/<lang>.yaml`, an entry's title is the term that file gives for the entry's id, as
it was found in sources of the language, and the entry's text writes the term in that form too. The title is the
term letter for letter: your task's check holds the two together, and names under `lacks` a title that differs.
That happens when the finder puts a term right after the title was written. Then write the new term as the
title, and put it in the place of the old one in the entry's text, whoever wrote that text, in the form each
sentence needs. In the workflow
the task `find-entry-terms` found it before you started. A term the file
marks `unsourced`, or does not hold, or holds with no status of a term that was found (`sourced` or `single`),
stops the entry: report it, and translate the others. In the workflow such
an entry is held back, and your signal names it under `held_back`: write no text and no title for it, and bind
no word to it. It is worked on in a later run, once its term is found.

Where the book keeps no such file, the title is the term a specialist work in the language uses. Many languages
keep the Latin or the English word. Invent none.

## A person's text

A person's text is paragraphs and `@image` lines, as many of each as the English has, and in its order: it
opens with why the person matters and then tells the life once, in order of time.

The person's name in its own script, `native` in `entry.yaml`, is not yours: the book shows it beside the title
in every language. Do not write it into the text in parentheses, and give it no key in the catalogue.

A person's text is in the past tense in English. Write it in the tense your language uses for a life in a
reference work, and keep the present where the English has it for what holds today of a living person.

In a person's own text the person is called by the entry's title, and by the term's `short` where the sentence
writes the name alone. The form the story's pages use for the name can be the form of one story's years, and is
not the entry's.

## The binding

The English text of the term's page binds one word, `[corvus](#corvus)`. Bind the same thing in the translated
text of that page: the word or words the translation writes for it, in the form the sentence has them, with the
same id.

- Bind the first use on the page, and change no other character of the text.
- Bind on that page alone, and once. The build fails on a translation that binds an entry its English text does
  not bind.
- Where the translated sentence has no word for the thing, because it was rendered another way, leave the page
  unbound and say so in your report: the page then shows no link in this language, and the glossary still lists
  the entry. In the workflow, write the choice down too, in the file your signal names as `unbound`,
  `content/<story>/.plan/glossary/unbound.yaml`, with the reason in a few words:

  ```yaml
  tr:
    corvus: the sentence names the bridge by "it"
  ```

  A term with a line there is asked for no binding again, and holds no stamp. Never write a line to end a task:
  the reviewer reads each one beside its sentence, and binds the word where the sentence has one.
- A page's text is the translator's and its reviewer's. You add the link and its two brackets, and change no
  other character. That holds most of all for a page that was reviewed and stamped before the story had its
  glossary: its words are settled, and you write none of them again.

## The commands

- `kitap i18n <lang> --story <story> --stale` lists what is missing or changed, the entries' catalogues and texts
  among it. Binding a word in English marks no page as changed, so a page shows there only where its English words
  changed.
- `kitap i18n <lang> --story <story> --check` reports a translated page whose glossary ids differ from its English
  text: each is a page you have yet to bind, or one you left unbound.
- `kitap i18n <lang> --story <story> --stamp` when the language is done, where the work was dispatched by hand.
  In the workflow nobody runs it: Winslow stamps.

## The review

In the workflow the finder of the terms is one of the producers you review, with either source of the texts. So
before you read an entry, read its term in `i18n/terms/<lang>.yaml`:

- **A term that was found.** Open each of its `sources` and read the quote in its file. The quote is of the
  thing the entry tells of, as the list's `what` and the entry's English text say it, and it writes the term. A
  quote of another thing with the same name, or a term the quote does not use for the thing, is a failure for
  `find-entry-terms`: name the id, the file, and what the quote is of.
- **A term marked `unsourced`.** It is an answer too, and it takes the whole entry out of the language. Read
  what the finder tried, in its report or in the file of addresses the book's rules name. Where a source of the
  language plainly has the term, or nothing shows that the finder looked, that is a failure for
  `find-entry-terms`.
- **You never write into the terms file,** and you never put a term right in a title or a text by yourself. The
  failure starts the finder again. When it has changed the term, the task of the glossary's translator asks for
  the title and the text again, and then you read the entry once more.

A failure for the finder costs no call to a model, also where a model wrote the texts: whatever rule of your book
tells you to write no failure for a model's draft does not hold for it.

The reviewer reads each entry beside its English text, holds its title against the book's terms where it keeps
them, and reads each bound word in its sentence: it is the thing the entry tells of, and the sentence reads as it
did. It runs `git diff -- content/<story>/pages` for the language's texts: every changed line differs from its old
line by the link alone. It fixes what it finds, and reports what it could not.

In the workflow the reviewer also reads each line of the file `unbound`: the sentence has no word for the thing,
or it binds the word and removes the line. Where a model wrote the entries' texts, the signal names
`model_drafts`, what every review of a model's draft shares: read it in full. A line of kitap's check that comes
back under `lacks` is the reviewer's to put right: an entry's text or title, or a page whose glossary ids differ
from its English. That can be a line in a page that was stamped long ago: it is still yours here, since the
reviewer of the pages reads nothing in a run whose pages are settled.

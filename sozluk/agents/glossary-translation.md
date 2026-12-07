# Translating a glossary

What differs for the `glossary-translator` and the `glossary-translation-reviewer` from the translation of a
story's pages, in every book. Read `glossary.md` beside this file first, for what an entry is and how a word is
bound. A book may keep rules of its own in `agents/glossary-translation.md`: read it after this one, and it comes
first where the two differ.

Commands are written here as `kitap <args>`. A book says in its own rules how it runs them.

## What is yours

For the story and the language of your dispatch, and for each term of `content/<story>/.plan/glossary/terms.yaml`:

- the entry's catalogue, `content/shared/glossary/<id>/i18n/<lang>.yaml`: its title and its sources;
- the entry's text, `content/shared/glossary/<id>/text/<lang>.md`;
- the binding of the term's word in the translated text of its page,
  `content/<story>/pages/.../<page>/text/<lang>.md`.

Nothing else. The story's own strings and page texts are translated already, and you change no word of them. An
entry that already has a text in your language, from another story's glossary, stands: read it, and where it is
wrong say so in your report.

## The title

Where the book keeps `i18n/terms/<lang>.yaml`, an entry's title is the term that file gives for the entry's id, as
it was found in sources of the language, and the entry's text writes the term in that form too. A term the file
marks `unsourced`, or does not hold, stops the entry: report it, and translate the others.

Where the book keeps no such file, the title is the term a specialist work in the language uses. Many languages
keep the Latin or the English word. Invent none.

## The binding

The English text of the term's page binds one word, `[corvus](#corvus)`. Bind the same thing in the translated
text of that page: the word or words the translation writes for it, in the form the sentence has them, with the
same id.

- Bind the first use on the page, and change no other character of the text.
- Bind on that page alone, and once. The build fails on a translation that binds an entry its English text does
  not bind.
- Where the translated sentence has no word for the thing, because it was rendered another way, leave the page
  unbound and say so in your report: the page then shows no link in this language, and the glossary still lists
  the entry.

## The commands

- `kitap i18n <lang> --story <story> --stale` lists what is missing or changed, the entries' catalogues and texts
  among it. Binding a word in English marks no page as changed, so a page shows there only where its English words
  changed.
- `kitap i18n <lang> --story <story> --check` reports a translated page whose glossary ids differ from its English
  text: each is a page you have yet to bind, or one you left unbound.
- `kitap i18n <lang> --story <story> --stamp` when the language is done.

## The review

The reviewer reads each entry beside its English text, holds its title against the book's terms where it keeps
them, and reads each bound word in its sentence: it is the thing the entry tells of, and the sentence reads as it
did. It runs `git diff -- content/<story>/pages` for the language's texts: every changed line differs from its old
line by the link alone. It fixes what it finds, and reports what it could not.

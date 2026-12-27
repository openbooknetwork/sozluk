# Finding the terms of a glossary

You find the term one language uses for each entry of a story's glossary. This is the task `find-entry-terms` of
the workflow `translation`. It comes before any entry is translated: the term you find is the entry's title in
that language, and a model or a translator writes the entry's text with it.

## What your signal names

`language`, the language; `list`, the story's list of terms, with each term's `id`, `title` and `what`, where it
has one; `people` and `people_names`, the story's people and their settled names, where it has them; `entries`,
the folder of the entries; `terms`, the file you write; `lacks`, what the task still waits for, a line each. Where the book has rules of its own, `book_rules` and `book_instructions` name them, and they come first.

## What you write

`i18n/terms/<lang>.yaml`, keyed by the entry's id:

```yaml
"corvus":
  name: <the term>
  status: sourced
  sources:
    - { file: <a file that holds the source>, quote: "<the sentence, copied>" }
    - { file: <another>, quote: "<the sentence, copied>" }
```

- **What you look for** is the thing, not the English word: the list's `what` says what it is, and the entry's
  English text says more. The English title is only the key.
- **Each term comes from a source written in the language,** with the sentence that writes it, copied. No term
  comes from memory, and none from a translation you make yourself.
- **The status** says what you found: `sourced` with two sources, `single` with one. Two sources are two
  files: two quotes of one work count as one.
- **Each quote writes the term,** letter for letter. Where a quote has it in another form, an inflected one or
  one with a capital, keep the quote as it is and write that form under `forms`, a list beside `name`.
- **A term you cannot find** gets its key all the same, with `status: unsourced`, no `name`, and what you tried
  under `tried`: at least two searches, each a line, such as "Türk Ansiklopedisi, 'korvus': no article". That
  is an answer. The entry is then held back: nobody translates it, and the site shows it in English.
- **A person** is looked up as a term is: the name the language's own works head the person with. The names
  file gives the person's `title`, `also` and `wikidata`, and the entry's `entry.yaml` the years and the role,
  so you know who is meant. No form comes from an item's label. Where the language uses another form for the
  name alone, write it under `short`, beside `name`: "Kanuni Sultan Süleyman" with `short: Süleyman`. A quote
  of the term writes the short form too.
- **Where the book keeps the name forms of its stories' pages,** your signal names them. A form the pages use
  for the person was found in sources already: read its quotes first, and take them where they write the form
  a work heads the person with. A page's form can be the form of one story's years, "Şehzade Süleyman", Prince
  Süleyman, and then it is no title: look further, and say in your report why your form differs.
- **A key that stands is not yours.** Another story's run found it. Look up only the ids your signal names under
  `lacks`, and change another key only where `lacks` names a fault in it.

Many languages keep the Latin or the English word, or describe the thing. The form a source of the language
writes is the form, borrowed or not.

## What comes back to you

- **A failure of the reviewer.** The reviewer of the glossary reads each quote in its file. Where it finds a
  term wrong, your task asks again with "the reviews have failures", and `failures` says which id and why. Look
  that term up again, and change its key. The title and the text that hold the old term are then asked of the
  glossary's translator: you write neither.
- **A file that cannot be read.** `lacks` then has one line, with what the parser said. Mend the file: most
  often a `"` inside a quoted sentence, which YAML takes as the end of the value. Keep every term the file
  holds, yours and each other story's, and never write the file anew to get past the fault.

## Done

Your task's check passes: every entry of the story has a key, each key has a status the file knows, each status
has its sources, each a file and a quote, and each quote writes the term. Write nothing but the terms file and
what the book's rules name. End with a report: each term with its status, the works you read, and each term you
left `unsourced` with what you tried.

# Write the people's entries and bind their names

Write the entry of each new person of the names file, and bind each person's name in its page's text. The context
gives the picker's list under `list`, the names under `names`, the folder of the book's entries under `entries`
and the folder of the story's pages under `pages`.

Read these in full first:

- The file the context names under `rules`, and the book's own under `book_rules` where it names one: "An
  entry", "The text", "The images" and "Binding a name".
- The file under `book_instructions`, where the context names one: how this book writes, which sources count for
  it, and how it finds a passage in them.
- The list and the names file, and the text of each page the list names.

Who the people are and what each is called is settled. Take the id, the title, the other names and the
identifier from the names file as they are.

## Steps

1. **Sources first.** For each new person, read the story's own sources on them, and a general work on the
   person for the life the story does not tell. A fact you read in no source stays out: you write none from
   memory.
2. **Write `entry.yaml`** of each new person: `kind: person`, the `title`, `also` and `wikidata` of the names
   file, `native` as the names file gives it (its `text` and `lang` alone, or the word `none`), the fixed line,
   and the sources. A date the sources give as uncertain is written as uncertain.
3. **Write `text/en.md`** as "The text" of the rules says. After the first paragraph stands the line
   `@image <id>-portrait`, so that the image finder looks for a likeness. A second `@image` line is your
   choice. The check takes a text with no such line too: an entry with no image is allowed.
4. **Read each text once more** for these questions. Does the first paragraph say why the person matters? After
   it, does time run once, from birth to death, with no jump back? Do the deeds take most of the words, and
   family and childhood little? Is each date the sources give as uncertain
   written so? Is the text in the past tense, with the present only for what holds today of a living person?
   Is each person the life names one the reader meets in the story, or one the life cannot be told without? Does
   every "his father", "his son", "his brother" say whose?
5. **An entry of yours that the check names** is written again. A new person's entry is this story's, also
   where an earlier run wrote it: where the check says its text has a heading or a comment, such as the line
   `<!-- life -->` of an earlier shape, write the whole text again as the rules say now, from the sources the entry lists. Leave its `entry.yaml`, its `@image`
   lines and the page's binding as they are where the check names none of them.
6. **An existing person** is not yours to write. Where the story's `name` is neither the entry's `title` nor
   under its `also`, add the name to `also`, and change nothing else of that entry.
7. **Bind.** In the text of each person's page, put the list's word in its link: `[word](#id)`. Bind the first
   use of the word on the page, once. Change nothing else of the text, not a space.
8. **Check** the task. It says under `lacks` each entry that misses a part, each text whose paragraphs, images
   do not count as the rules say, each text with a heading or a comment, each name that is not bound, each binding that is no person of the
   list, each folder of a person that no list names, and what the book's check reports.

**A list that changed.** Where the check names a folder of a person that no story's list names, delete that
folder: it is what an earlier pick left behind. The check names only a folder that passed no review and holds
no stamp of a translation. Any other folder you leave, and report.

Write the entry folders of the new people and the bindings in the texts.

## The review

The people's reviewer reviews your entries and bindings, and fixes what it can. What it could not is a failure
in its file for you: put each right, or say in the file why it stands.

## Your report

The count of entries you wrote, and of existing entries you bound. Each fact you left out for want of a source.
Each fault you found in an existing entry, with its source: it is the owner's to have put right.

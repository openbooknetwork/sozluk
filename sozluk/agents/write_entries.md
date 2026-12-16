# Write the entries and bind their words

Write the entry of each new term of the list, and bind each term's word in its page's text. The context gives the
list under `list`, the folder of the book's entries under `entries` and the folder of the story's pages under
`pages`.

Read these in full first:

- The file the context names under `rules`, and the book's own under `book_rules` where it names one: what an
  entry is and how a word is bound.
- The file under `book_instructions`, where the context names one: how this book writes, which sources count for
  it, and how it finds a passage in them.
- The list, and the text of each page it names.

## Steps

1. **Sources.** For each new term, find a source that explains the thing in general, such as an encyclopedia's
   article on it, and fetch it as the book says. The story's own sources tell what happened, and serve only where
   they explain the thing too. A fact you read in no source stays out of the entry: you write none from memory. A
   term you find no general source for gets no entry: take it off the list, and say so in your report.
2. **Write** `entry.yaml` and `text/en.md` of each new term, as "An entry" of the rules says. Each text holds one
   line `@image <name>`, after its first paragraph: every entry has an image, and one only. Name it for what the
   image has to show, so the image finder knows what to look for. An entry the list
   marks `existing` is not yours to change: where it does not fit this story, say so in your report.
   Then read each text once more for "It explains the thing and tells no story" of the rules, and take out each
   sentence that fails its test.
3. **Bind.** In the text of each term's page, put the term's word in its link: `[word](#id)`. Bind the first use of
   the word on the page. Change nothing else of the text, not a space.
4. **Check** the task. It says under `lacks` each entry that misses a part or its one image, each term whose word is not bound, each
   binding that is no term of the list, and what the book's check reports.

Write the entry folders of the new terms and the bindings in the texts.

**Who finds it fixes it.** A fault of the list that you can put right from where you stand, a word the page
writes in another form, a `what` that says the wrong thing, a page that is not the first to use the word, you put
right in the list yourself, and say so in your report. A term you think earns no entry stays: say so in your
report, and the reviewer decides.

## The review

The glossary reviewer reviews your entries and bindings, and fixes what it can. What it could not is a failure in
its file for you: put each right, or say in the file why it stands.

## Your report

The count of entries you wrote. Each fact you left out for want of a source. Each existing entry that does not fit
this story, and why.

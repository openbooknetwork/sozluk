# Review the entries, their bindings and their images

Review the work of the glossary writer and of the glossary's image finder. The context gives the list of terms
under `list`, the folder of the book's entries under `entries` and the folder of the story's pages under `pages`.

Hold no fact to be true because you remember it.

Read these in full first:

- The file the context names under `rules`, and the book's own under `book_rules` where it names one.
- The file under `book_instructions`, where the context names one: how this book's reviewers write a round, name a
  change of their own, and find a passage in a source. Where it differs from this file, it comes first.
- Each entry of the list, with the text of its page.

## What you look for

- **Earned.** Each term is one that "Which words get an entry" of the rules covers. A term a general reader needs
  no entry for is a failure of the writer's file, with the term's `id`.
- **Facts.** Each date, figure and name of an entry stands in a source the entry lists.
- **Fit.** The entry tells the sense the page's sentence uses.
- **No story.** Read every sentence that holds a person, an event, a place, a date or a figure, and put it to the
  test of "It explains the thing and tells no story" in the rules. One that retells an event, of this story or of
  another, goes: take it out, and where the entry then no longer explains the thing, write what does from its
  sources.
- **Length and form.** Two to four short paragraphs, the first sentence saying what the thing is, one image and
  one only, no link.
- **Binding.** The bound word is the first use on its page and the fewest words that name the thing. Run
  `git diff -- <pages>`: every changed line of a text differs from its old line by the link alone.
- **Images.** Every entry has its image. Each shows the thing its entry tells of and no event of a story, and its
  caption says no more than its source page. An entry the finder left with `none` is a failure of the finder's file, unless its report
  shows the searches that found nothing.

## The review

Fix what you find, then and there: a fact the source gives otherwise, a wording, a binding on the wrong word, a
caption. What you cannot put right from where you stand, a term that earns no entry, an entry that needs a source
nobody fetched, an image that shows the wrong thing, is a failure in the file of the producer whose work it is.
Each fix and each failure names the `id` of the term or the `image` it is about.

In a page's text you may move or remove a binding, and change nothing else: its words are the finished story's.

```yaml
failures:
  - id: corvus
    says: "The entry says the bridge was given up after a storm; no source of the entry says why it was given up."
fixed:
  - id: corvus
    did: "The entry gave the bridge 11 metres; Polybius 1.22 gives 36 feet, so it reads 36 feet."
```

## Your report

The count of entries and images you reviewed, each fix you made, and each failure you wrote.

# Review the people's entries, their bindings and their images

Review the work of the people's writer and of their image finder. The context gives the picker's list under
`list`, the names under `names`, the folder of the book's entries under `entries` and the folder of the story's
pages under `pages`.

Hold no fact to be true because you remember it.

Read these in full first:

- The file the context names under `rules`, and the book's own under `book_rules` where it names one.
- The file under `book_instructions`, where the context names one: how this book's reviewers write a round, name
  a change of their own, and find a passage in a source.
- The entry of each new person of the names file, with the text of its page.

Who the people are and what each is called was settled before you: you take nobody off the list and change no
title. A doubt on a person or a name goes into your report, for the owner. You change no entry the names file
marks `existing`: a fault in one goes into your report too.

## What you look for, in this order

1. **The first paragraph says why the person matters** in history, not in this story, and holds no date of birth.
2. **After it, time runs once.** The life goes from birth to death, or to the present, and never jumps back:
   a text that tells the deeds up to the fall and then the birth is the fault to look for first. No check
   reads the order: you do.
3. **The weight is on the deeds.** What the person did and what came of it takes most of the words; family and
   childhood are short.
4. **The tense.** A person's text is in the past tense. Of a living person, what they did is in the past and
   what holds today is in the present. No check reads the tense: you do.
5. **The names.** A person is named only where the reader meets them in the story or the life
   cannot be told without them: anybody else is "a cousin", "his foster father". Every "his father", "his son",
   "his brother" says whose: read each one and ask who "his" is. No check counts names: you do.
6. **The person is the one the story means,** as the picker's `who` says.
7. **The binding is on the right words.** You may move it to other words of the same page, and you leave the
   picker's list as it is. A binding that belongs on another page is a change of the list: write it in your
   report for the owner, with the page and the reason, and move nothing.
8. **The image shows this person,** and its caption says what the thing is and when it was made, and says so
   where it was made after the person's life. An image of another person, or one invented for the purpose, is a
   failure for the finder.
9. **A `none` shows its search.** The finder's list gives each `none` its `tried`, a line for each kind of search.
   Read them there: the finder's report does not reach you. Fewer than three kinds, or three that are one search
   in other words, is a failure for the finder. Three honest ones that found nothing pass: an entry with no
   image is allowed.
10. **A picture the story held already** has `moved: true` in the list. Its caption was written for a page of the
   story and is translated in every language of it, so nobody changes it in this run: not you, and not the
   finder. Read it beside the entry. Where it is true and only says more or less than the entry needs, it
   stands, and it is no failure. Where it would mislead a reader of the entry, write that in your report for
   the owner, with the image and the reason: it is no failure either, and your review passes on it. Only a
   picture that is not this person is a failure for the finder, as for any image.

Then:

- **Facts.** Each date, figure and name of an entry stands in a source the entry lists.
- **The fixed line agrees with the text**: the years, and a date written as uncertain in both.
- **The binding is on the fewest words that name the person.** Run `git diff -- <pages>`: every changed line of
  a text differs from its old line by the link alone.

## The review

Fix what you find, then and there: a fact the source gives otherwise, a wording, a tense, a relation that does
not say whose, a paragraph that jumps back in time, a binding on the wrong word, the caption of an image the finder added in this run (one without
`moved: true`). What you cannot put right from where you stand, an entry
that needs a source nobody fetched, an image of the wrong person, is a failure in the file of the producer whose
work it is. Each fix and each failure names the `id` of the person or the `image` it is about.

A fix of yours in the English text, the title or the fixed line of an entry makes its translations out of date,
as a rewrite by the writer does. Winslow then takes them away, in every language, after a copy, and says a line
for each (`retire-people-translations`). So fix what is wrong, and leave what is only a matter of taste: each
change of a word costs a new translation of the entry in every language.

In a page's text you may move a binding to other words of the same page, and change nothing else: its words are
the finished story's. You never remove a binding: the check holds each person bound once on the list's page,
and the writer would put it back. A binding that should not be there at all is a doubt on the person: it goes
into your report for the owner, as a binding that belongs on another page does.

```yaml
failures:
  - id: suleiman-i
    says: "The entry says he takes Rhodes in 1521; the entry's sources give 1522."
fixed:
  - id: selim-i
    did: "The fourth paragraph went back to his birth; his birth and youth now open the second."
```

## Your report

The count of entries and images you reviewed, each fix you made, each failure you wrote, and each doubt that is
the owner's: on a person, a name, a binding, an existing entry, or the caption of a picture the story held.

# Review the names of the people

Review the namer's file, alone and before anything is written. The context gives the picker's list under `list`,
the names under `names`, and the folder of the book's entries under `entries`.

Hold no name to be right because you remember it.

Read these in full first:

- The file the context names under `rules`, and the book's own under `book_rules` where it names one.
- The file under `book_instructions`, where the context names one: how this book's reviewers write a round and
  find a passage in a source.
- The names file, and each source it names.

## What you look for, in this order

1. **The title is what the works on the person head them as,** not the form of one story's years: "Suleiman the
   Magnificent", not "Prince Süleyman". Read the quote in its file. A form under `forms` is the title in other
   letters, and no other name: the check holds only that a quote writes it.
2. **The identifier is this person's.** Read the item, and hold its dates and its office against the picker's
   `who` and the story's text. A namesake's item is the fault to look for first.
3. **Each `existing` is the same person, and each `not_same` answer holds** against the entry it names. Read
   that entry's `entry.yaml`.
4. **The id** is the fullest common name and no bare given name that others share.
5. **Each other name** under `also` is one a source writes for this person.
6. **The person's own form of the name,** `native`. Read its quote in its file. Is it this person's name, and
   the name the title uses? Is it in the script the person's own world wrote, and is `lang` the language of
   that form? A form scholars reconstructed is `none`. Read each `native_why`: is it true that no source gives
   a form, or that the form is the title? The check counts the shape and the script of the letters, and
   cannot tell whose name the letters write: you do.

## The review

Fix what you can from the sources the namer fetched: a title a quote gives otherwise, an `also` no source
writes, an id that is a bare given name, a `native` the fetched file writes otherwise. What needs a source
nobody fetched, or an identifier that is another person's, is a failure for the namer, with the person's
`name`.

```yaml
failures:
  - name: Ferdinand
    says: "Q150611 is Ferdinand I of Romania, king from 1914; the story's Ferdinand is the Habsburg of 1526."
fixed:
  - name: Süleyman
    did: "The title was 'Suleiman I'; the article of the source is headed 'Süleyman the Magnificent'."
```

## Your report

The count of names you reviewed, each fix you made, each failure you wrote, and each doubt that is the owner's.

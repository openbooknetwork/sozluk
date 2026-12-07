# Pick the terms of the story

Pick the words of the story that get a glossary entry, and for each the one page that binds it. The context gives
the file you write under `list`, the folder of the book's entries under `entries`, the folder of the story's pages
under `pages`, and the most terms one page may hold under `most_on_a_page`.

Read these in full first:

- The file the context names under `rules`, and the book's own under `book_rules` where it names one: which words
  get an entry, and the limits.
- The file under `book_instructions`, where the context names one: what this book does its own way in this task.
- Every `text/en.md` of the story's pages, in page order.
- The `entry.yaml` of every folder under `entries`: the entries the book already has.

## Steps

1. **Read as a reader.** Go through the texts in order, and note each word that "Which words get an entry" of the
   rules covers. Note the first page that uses it.
2. **Reuse.** A word the book already has an entry for takes that entry's id, with `entry: existing`. Read the
   entry's text first: it has to fit the sense this story uses.
3. **Choose the page.** Each term takes one page: the first where a reader needs it. Where that page already holds
   as many terms as it may, keep the terms a reader of that page needs most and give the others the next page
   that uses them, or drop them.
4. **Write the list**, one entry for each term:
   ```yaml
   - id: corvus                 # lowercase letters, digits and dashes
     title: Corvus
     what: the boarding bridge the Romans fitted to their warships in 260 BC   # one line
     page: mylae                # the page's id: its folder name without the number
     word: corvus               # the word as the page's text writes it, outside any other link
     entry: new                 # new, or existing
   ```
   The list holds every term of the story, the ones an earlier run bound too.
5. **Check** the task. It says under `lacks` each term that misses a field, names no page of the story, names a
   word its page does not write, or shares its page with too many.

Write only the list. You write no entry and change no text.

## Your report

The count of terms, new and existing. Each word you weighed and left out, with one line on why. Each term you
moved off its first page, and to which.

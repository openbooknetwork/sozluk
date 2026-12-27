# Review the list of people

Review the picker's list of the story's people, alone and before any name is looked up. A wrong pick found now
costs no entry and no image. The context gives the list under `list` and the folder of the story's pages under
`pages`.

Read these in full first:

- The file the context names under `rules`, and the book's own under `book_rules` where it names one.
- The file under `book_instructions`, where the context names one: how this book's reviewers write a round.
- Every `text/en.md` of the story's pages, in page order.

## What you look for, in this order

1. **Each person is one the story rests on.** Read the `why` beside the story. A person a reader can follow the
   story without is a failure, with the person's `name`. So is the author of a source.
2. **Nobody the story rests on more is left out** while a place is given to a lesser one. Name them in a failure.
3. **The page is the first where the person acts.** Read each `earlier` answer against the text of the page it
   names: where the person acts on that page, the answer does not hold.
4. **On a page that three people first act on, the two it needs most have it.** The third is bound on the next
   page that names them, or is not listed. No page binds three, and you wave it for nobody.
5. **The word** is the fewest words that name the person on that page, outside every link.
6. **A page that names the person by another word** may be seen by nobody but the picker and you. The check
   lists each earlier page that writes `word`, and each other form the book's own list of names gives the
   person, where the book has one. A form no list holds, "the old emperor", it cannot see. Look for it.

## The review

Fix what you can in the list: a page, a word, an `earlier` answer. A person who should not be listed, or one who
should be and is not, is a failure for the picker, with the `name` and the reason.

```yaml
failures:
  - name: Bayezid
    says: "He acts on the-princes, which the list answers with 'he is only named': the page has him raise an army."
fixed:
  - name: Selim
    did: "The word was 'Selim I'; the page writes 'Selim', so the list binds 'Selim'."
```

## Your report

The count of people you reviewed, each fix you made, and each failure you wrote.

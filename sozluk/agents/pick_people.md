# Pick the people of the story

Pick the people of the story that get an entry in the glossary, five at most, and for each the one page that
binds the name. The context gives the file you write under `list`, the folder of the story's pages under `pages`,
the most people a story may have under `most_in_a_story`, and the most one page may bind under `most_on_a_page`.

Read these in full first:

- The file the context names under `rules`, and the book's own under `book_rules` where it names one: who is
  picked, the limits, and the page that binds a name.
- The file under `book_instructions`, where the context names one: where this book keeps its list of the
  story's people.
- Every `text/en.md` of the story's pages, in page order.

You say who and where. You write no id, no title and no identifier, you read no entry of the book, and you look
nothing up: the namer does that from your list.

## Steps

1. **Read as a reader.** Go through the texts in order. For each person, note what of the story rests on them,
   the first page where they act, and each earlier page that only names them.
2. **Choose** by how much the story rests on a person. Take nobody who appears on one page only. Never take the
   author of a source: a book's list of people may hold historians. A story may rest on no one person, and then
   the list is empty, `[]`.
3. **Choose the page**: the first where the person acts. Where that page would bind three people, follow "Three
   people on one page" of the rules: two a page, with no exception.
4. **Write the list**, one entry for each person:
   ```yaml
   - name: Süleyman              # the person's name in the book's list of people for this story
     who: Ottoman sultan from 1520, who takes the state to its widest reach      # one line
     why: every chapter of the story follows his campaigns                       # one line: what rests on him
     page: the-accession         # the page's id: its folder name without the number
     word: Süleyman              # the name as that page's text writes it, outside every link
     earlier: []                 # each earlier page that writes the word, with why it does not bind
     later: {page: belgrade, word: Süleyman}     # one later page that names the person
   ```
   Under `earlier`, one line for each page before `page` that writes the word, or another name the book's
   list gives the person:
   `- {page: the-princes, why: "names him in a list of the sultan's sons; he does nothing"}`. A person who was
   moved off an earlier page has that page there, and needs no `later`.
5. **Check** the task. It says under `lacks` each person that misses a field, each page that binds more than
   two, each word its page does not write outside a link, each earlier page that writes the word and has no
   answer, and each person with no later page.

Write only the list. You write no entry and change no text.

## The review

The people's reviewer reads your list before anybody looks a name up. What it could not put right is a failure
in its file for you: put each right, or say in the file why it stands.

## Your report

The count of people. Each person you weighed and left out, with one line on why. Each person you left out
because no page could bind them, with the page that named them. Each person you moved off their first page, and
to which.

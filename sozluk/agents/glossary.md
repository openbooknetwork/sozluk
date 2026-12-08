# The glossary

The rules every book shares for the glossary of a story: which words get an entry, how an entry is written, and
how a word of a text is bound to it. A glossary is made of a finished story. Nothing of it stands in for a step
that builds a story, and no task that builds one is run for it.

A book may keep rules of its own in `agents/glossary.md`. Where a task's signal names that file under
`book_rules`, read it after this one: it comes first where the two differ.

Commands are written here as `kitap <args>`. A book says in its own rules how it runs them, such as through its
engine's command.

## Who finds it fixes it

An agent of the glossary that finds a fault puts it right then and there, where it can from where it stands, and
says what it did. The reviewer fixes an entry, a binding or a caption. The writer fixes the picker's list. The
image finder fixes a fault it meets in an entry. Only what an agent cannot put right goes back to the agent whose
work it is.

In a page's text an agent of the glossary adds, moves or removes a binding and changes nothing else: the words
are the finished story's.

## What a reader gets

A word of a text that is bound to an entry is underlined. A click opens the entry beside the text: a title, a few
paragraphs, an image, and its sources. The story's last item in the contents is its glossary,
with every entry the story's texts bind.

## Which words get an entry

A word gets an entry when a general reader would picture the wrong thing or nothing at all:

- a word that means something narrower here than in everyday speech: the "elephant" of a Carthaginian army is a
  war elephant, the "tank" of a German attack in 1940 a Panzer of a known type;
- a thing or an idea the text has no room to describe: a quinquereme, a synapse, a limit.

A word gets no entry when:

- the page's text already says what it is, in as many words as an entry would open with;
- it is a proper name the story itself tells of, such as a person or a place;
- a dictionary of the reader's own language gives the sense the text uses.

A story of a hundred pages has perhaps ten to twenty entries. Most pages bind no word.

## The limits, which the build holds

- A page binds three words at most.
- A page binds an entry once.
- An entry is bound on one page of a story: the first page where a reader needs it. A later page writes the word
  plain.

`kitap check <story>` fails on each of these, and says which page and which entry.

## An entry

An entry is a folder of the book, `content/shared/glossary/<id>/`, and serves every story of the book that binds
it. The book has one glossary, and no story has its own.

```
content/shared/glossary/corvus/
  entry.yaml      title, sources
  text/en.md      the entry's text
```

```yaml
# entry.yaml
title: Corvus
sources:
  - "Polybius, Histories 1.22–23."
```

- **The id** is the English term in lowercase with dashes, singular: `war-elephant`, `quinquereme`.
- **The title** is the term as a dictionary heads it: "War elephant".
- **The text** is two to four short paragraphs, 60 to 150 words. The first sentence says what the thing is. The
  rest says what a reader of these stories needs: how it works, when it was in use, what it changed. It is written
  as the book asks a page's text to be written.
- **It serves every story.** An entry tells nothing of one story that a reader of another story would have to
  know the story for. "It won Mylae" is fine; "as the last page showed" is not.
- **It links nothing.** An entry binds no word and holds no other link of a page's text: the build fails on both.
- **Its facts are sourced** as the book asks of a page: each date, figure and name of the text stands in a source
  the entry lists.
- **It has one image**, and one only. It stands in the text as a line of its own, `@image <name>`, after the first
  paragraph, with a name of your own that says what the image has to show, such as `corvus-model`. The name is a
  placeholder until the glossary's image finder gives it an image. An idea that nothing pictures takes the image
  that stands for it best: a portrait of the person who framed it, a document, a diagram, a map.

## Binding a word

A text binds a word with `[word](#id)`: the word as the sentence writes it, then the entry's id.

```
The Romans then fit their ships with the [corvus](#corvus), a boarding bridge 11 metres long.
```

- Bind the first use of the word on the page, and the fewest words that name the thing: `[elephants](#war-elephant)`,
  not `[his thirty-seven elephants](#war-elephant)`.
- Change no other character of the text. The texts are finished and reviewed. A binding changes no fingerprint of
  the work that made the story and marks no translation as changed, and any other edit does both.
- A word inside another link of the text cannot be bound.

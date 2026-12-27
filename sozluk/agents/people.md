# The people of a glossary

The rules every book shares for the people of a story's glossary: who gets an entry, how the entry is written, and
how a name is bound to it. They are made of a finished story, as the terms of its glossary are, in the same
workflow. `glossary.md` beside this file holds the rules of a term, and they are not the rules of a person: a
term's entry tells no story, and a person's entry tells a life.

A book may keep rules of its own in `agents/people.md`. Where a task's signal names that file under
`book_rules`, read it after this one: it comes first where the two differ.

Commands are written here as `kitap <args>`. A book says in its own rules how it runs them.

## What a reader gets

A name that is bound to an entry is underlined. A click opens the entry beside the text: the name, a line with
the years and the role, a few paragraphs, a likeness, and the sources. The list at the story's end shows its
people first, each with the page where the name is bound, and then its terms.

## The limits, which the build holds

- A story has five people at most.
- A page binds two people at most, with no exception. Nobody waves it: not an agent and not the owner.
- A person is bound once a story, on one page.
- These counts are apart from those of the terms: a page may bind three terms beside its two people.

`kitap check <story>` fails on each, and says which page and which person.

## Who is picked

- A person the story rests on: without them a reader cannot follow it. How often a name is written does not
  decide it.
- Nobody who appears on one page only.
- Never the author of a source. A book's list of people may hold historians.
- Living or dead does not matter.

## The page that binds the name

A name is bound on the first page where the person acts. A page that only names the person, in a list or as
somebody's father, does not bind them: the list says so for each such page, under `earlier`.

**Three people on one page.** Where three people first act on one page, the two that page needs most are bound
there. The third is bound on the next page that names them, outside every link, with the first page under
`earlier` and the reason, such as "binds two already: Selim and Bayezid". Where no later page names them, the
person is not one of the story's people: the list leaves them out, and the report names them. The same holds
where the first page writes the name only inside another link: the next page that writes it plain binds it, or
the person is not listed.

## One entry for a person

An entry is a folder of the book, `content/shared/glossary/<id>/`, beside the entries of the terms, and serves
every story of the book that binds it. One person has one entry in the whole book.

- **A name does not tell who a person is.** Two people share a name, and one person has two. So an entry holds
  an identifier, `wikidata`, the person's item, `Q` and digits, or `none` where the person has no item.
- **A second story binds the same entry.** Its names file gives the entry's id and `entry: existing`, with the
  entry's own title and identifier. It writes nothing of the entry but one thing: its own name for the person
  under `also`, where that name is missing.
- **Nobody changes an existing entry in a run.** An agent that finds a fault in one reports it to the owner,
  with the source, and changes nothing. The owner has it put right in the story that made the entry: the one
  whose names file gives the entry's id with `entry: new`.
- **A matching name is answered.** Where a name of a person equals a name of another entry of the book, the
  names file says which it is: the same person, by that entry's id and `entry: existing`, or another one, by a
  line under `not_same` with the reason.

## An entry

```
content/shared/glossary/suleiman-i/
  entry.yaml      kind, title, also, wikidata, born, died, role, sources
  text/en.md      the entry's text
```

```yaml
# entry.yaml
kind: person
title: Suleiman the Magnificent
also: ["Süleyman", "Süleyman I", "Prince Süleyman"]
wikidata: Q8474
born: "1494 or 1495"
died: "1566"
role: Ottoman sultan from 1520
sources:
  - "Feridun Emecen, \"Süleyman I\", TDV İslâm Ansiklopedisi."
```

- **The id** is the fullest common name of the person in lowercase with dashes, and never a bare given name
  that others share: `suleiman-i`, `ferdinand-i-of-habsburg`, `douglas-haig`.
- **The title** is the name a reader would look the person up under, as the works on the person head it. It may
  be fuller than the name a story writes.
- **`also`** lists every other name the book's stories write for the person, letter for letter.
- **The fixed line** is `born`, `died` and `role`, each a string in quotes. `born` and `role` are always there.
  `died` is there, or `living: true` is: never both, never neither. A date the sources give as uncertain is
  written as uncertain, in words: "about 1470", "1494 or 1495", "unknown". `role` is one line of 80 characters
  at most.
- **`native`** is the name as the person's own world wrote it: `native: {text: "源 頼朝", lang: ja}`, or
  `native: none`. The namer finds it and the writer copies its `text` and `lang` from the names file, letter for
  letter. The book shows it in parentheses beside the title, in every language but its own. So no text writes
  it: not the English, and no translation. It is no string of a catalogue, and nobody translates it.
- **Each entry lists its sources.** The story's own sources count in full. A general work on the person is asked
  for beside them, for the life the story does not tell.

## The text

```
Suleiman ruled the Ottoman state for 46 years and took it to its widest reach in Europe. …

@image suleiman-i-portrait

Suleiman was born at Trabzon in 1494 or 1495, the only son of Selim I. He came to the throne in 1520. …

He took Belgrade in 1521 and Rhodes in 1522, and broke the army of Hungary at Mohács in 1526. …

His law codes ordered the state's land and taxes for two centuries. … He died in 1566 on campaign in Hungary.
```

- **Five paragraphs at most, and 400 words at most.**
- **The first paragraph says why the person matters** in history, not in one story. It holds no date of birth.
  Two or three sentences.
- **Then the life in order of time, from birth to death,** or to the present for a living person, in four
  paragraphs at most. What the person did is told where it happens in the life. Time runs once: the text
  never goes on to the person's fall and then back to the birth.
- **The weight is on the deeds.** What the person did and what came of it takes most of the words. Family and
  childhood are short: a sentence or two, enough to say where the person came from.
- **Paragraphs and `@image` lines, and nothing else.** No heading and no comment: the line `<!-- life -->` of
  earlier entries is no longer written, and the check refuses a text that holds it.
- **A person's text is in the past tense:** "Suleiman ruled", "he was born", also where the book's pages tell
  their story in the present. Of a living person, what they did and what happened is in the past tense, and
  what holds today is in the present: "She won the prize in 2009. She teaches at Ankara."
- **Few names.** Name a person only where the reader meets them in the story, or where the life
  cannot be told without them. Anybody else is named by what they are to the person: "a cousin", "his foster
  father", "a rival general". A reader cannot hold six new names in two paragraphs.
- **Every relation says whose.** After two men are named, "his father" can be either's. Write whose it is:
  "Yoshinaka's father", or build the sentence so that one man stands in it.
- **Spoilers are allowed.** The entry tells the whole life and may name events of the book's stories.
- **It links nothing.** An entry binds no word and holds no other link of a page's text.
- **Its facts are sourced** as the book asks of a page: each date, figure and name stands in a source the entry
  lists. No fact comes from memory.
- **A living person:** only what published sources say of the public life.
- **No heading, no list and no quote.** A block is what stands between two empty lines. Each `@image` line is
  a block of its own. A paragraph may start with a word in italics, `*The Tale*`: a list
  is a star or a dash with a space after it.

## The images

- The text holds two lines `@image <name>` at most, and may hold none: an entry with no image is allowed.
- The first line stands after the first paragraph and is named `<id>-portrait`. The writer writes it for a new
  person, so that the image finder looks: with no line, nobody looks.
- The second is the writer's choice: a second likeness, or a thing of the person's work.
- An entry may end up with no image: the finder answers `none` for a name after a real search, and the line
  then shows nothing. That is no fault of the entry, and no reviewer fails it for that. The finder's list holds what was tried, at least three kinds of search, so its reviewer
  can read it.
- A likeness may be made long after the person's life: a later painting, a statue, a coin, a page of a
  manuscript. Its caption says what it is and when it was made. Never an image invented for the purpose.
- An image of an entry is the book's, a folder of `content/shared/images/`: an entry serves every story. A
  picture the story already shows on a page is used again, and never added a second time. The book's image
  command, given the same source and no story, moves the story's folder to the book's images as it is, with its
  captions in every language. That is the one file of a finished story that the people's image finder may move.
- The caption of such a picture was written for a page of the story, and nobody changes it in a run: it is
  translated already. The finder takes the picture only where its caption is true of it. A reviewer who finds
  that it would mislead beside the entry says so in the report for the owner, and fails nobody for it.
- A binding is never removed in a run. One that should not be there is a doubt for the owner.

## Binding a name

A text binds a name with `[name](#id)`: the name as the sentence writes it, then the entry's id.

```
In 1520 [Süleyman](#suleiman-i) follows his father on the throne.
```

- Bind the first use of the name on the page, and the fewest words that name the person.
- Change no other character of the text. The texts are finished and reviewed.
- A name inside another link of the text cannot be bound.
- The page is the picker's list's. Which words of that page carry the link is the writer's choice, and the
  reviewer may move it to other words of the same page. A move to another page changes the list: it is reported
  to the owner, and goes through the picker and the list's review again.

## Other languages

The name in another language is not found here. Each language finds it when the story is translated into it, in
sources of that language. Until then that language shows the English entry.

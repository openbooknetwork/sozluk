# Settle the names of the people

For each picked person, look the person up in sources and settle the actual name: what the entry is headed, what
else the person is called, and who the person is among everyone of that name. The context gives the picker's list
under `list`, the file you write under `names`, and the folder of the book's entries under `entries`.

Read these in full first:

- The file the context names under `rules`, and the book's own under `book_rules` where it names one: "One
  entry for a person" and "An entry".
- The file under `book_instructions`, where the context names one: how this book fetches a source and holds a
  quote against it.
- The picker's list.
- The `entry.yaml` of every folder under `entries` that says `kind: person`: the people the book has already.

No name comes from memory. You settle the English name alone: the name in another language is found when that
language is translated.

## Steps

1. **Find works on the person**, a general one first, such as an encyclopedia's article, and fetch them as the
   book says. The picker's `who` and the story's text say which person of that name is meant.
2. **The title** is what the works head the person with, not the form of one story's years: "Suleiman the
   Magnificent", not "Prince Süleyman".
3. **The identifier.** Find the person's Wikidata item and read it: its dates and its office are this person's
   and no namesake's. Write `none` where the person has no item.
4. **The other names.** Collect each other name the sources write for the person. The picker's `name` is among
   them where it is not the title.
5. **The book's entries.** Where an entry is this person, give its id, `entry: existing`, and the entry's own
   title and identifier. Where a name of this person equals the title or an `also` of an entry of another
   person, answer under `not_same` with that entry's id and the reason. The same for two people of your own
   file who share a name: each answers for the other.
6. **The id** of a new person is the fullest common name in lowercase with dashes, and never a bare given name
   that others share.
7. **The person's own form of the name,** for each new person: the name the title uses, in the script the
   person's own world wrote it in, as a source gives it. "源 頼朝" for Minamoto no Yoritomo, "سليمان" for
   Suleiman. The book shows it in parentheses beside the title, in every language.
   - One form only, for the name the title uses, and from a source: copy it out of the fetched file.
   - `lang` is the tag of the language of that form: `ja`, `ota`, `grc`, `la`, `fr`. Where the check says its
     table does not hold the language, write the script as the second part of the tag: `chg-Arab` for
     Chagatai in Arabic letters. Never write the tag of another language to pass the check.
   - `text` is the name alone: no year, no comma, no second form beside it.
   - `native: none`, with a `native_why`, where no source gives such a form, where the form scholars write is
     reconstructed and no source of the time has it, or where the form is the title itself. For a name in Latin
     letters there is a form only where the original spelling differs from the title: "Napoléon".
   - Which form is the person's own is your judgment, and the names' reviewer holds it. The check counts the
     shape, the script of each letter by a fixed table, and that your quote writes the form letter for letter.
   - **A line that lacks only this field:** where the check asks for `native` alone, as in a story whose names
     were settled before this rule, find that one field and write it. The rest of the line passed its review:
     look nothing else up again and change nothing else.
8. **Write the file**, one line for each person of the list and no other:
   ```yaml
   - name: Süleyman              # the picker's name, letter for letter
     id: suleiman-i
     title: Suleiman the Magnificent
     also: ["Süleyman", "Süleyman I"]
     wikidata: Q8474             # or none
     entry: new                  # new, or existing
     not_same: []                # - {id: <another entry>, why: "<who that one is, and who this one is>"}
     native:                     # for a new person; or `native: none` with `native_why: "<the reason>"`
       text: "سليمان"
       lang: ota
       file: <a file of the book that holds the source>
       quote: "<the sentence that writes the form, copied>"
     sources:
       - {file: <a file of the book that holds the source>, quote: "<the sentence, copied>"}
   ```
   Each quote stands in its file as you copy it. For a new person, one quote writes the title, letter for
   letter. Where the works write it with other letters, "Süleyman the Magnificent" for the title "Suleiman the
   Magnificent", keep the quote as it is and write the form it has under `forms`, a list beside `title`. The
   title is the form the book writes; a quote never decides its spelling.
9. **Check** the task. It says under `lacks` each person with no line, each field that misses, each quote that
   does not stand in its file, each entry of the book that has this identifier under another id, and each
   matching name with no answer.

You write two things: the names file, and the sources the book has you fetch, with the list of their addresses.
You write no entry and change no text.

## The review

The names' reviewer reads each name against the sources you fetched. What it could not put right is a failure in
its file for you: look that person up again, or say in the file why the name stands.

## Your report

Each person with the title, the id and new or existing. Each person whose works disagree on the name, with the
forms you weighed. Each person with `wikidata: none`, and what you searched for.

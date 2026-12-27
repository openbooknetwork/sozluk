"""The people of one story's glossary, as they stand on the disk. A person's entry is a folder of the book's one
glossary, `content/shared/glossary/<id>/`, beside the entries of its terms. Its `entry.yaml` says `kind: person`,
and a page binds the name with the link a term has, `[Selim](#selim-i)`.

- The picker's list, `content/<story>/.plan/glossary/people.yaml`: at most five people, each by the name the story
  writes, with the page that binds the name. The picker says who and where, and writes no id and no title.

      - name: Süleyman              # the person's name in the book's list of people for this story
        who: Ottoman sultan from 1520, who takes the state to its widest reach
        why: every chapter of the story follows his campaigns
        page: the-accession         # the page that binds the name
        word: Süleyman              # the name as that page's text writes it, outside every link
        earlier: []                 # each earlier page that writes the word, with why it does not bind
        later: {page: belgrade, word: Süleyman}     # one later page that names the person

- The namer's file, `.plan/glossary/people-names.yaml`: each picked person's id, English title, other names and
  identifier, from sources, and whether the book has the entry already.

      - name: Süleyman              # the picker's name, letter for letter
        id: suleiman-i
        title: Suleiman the Magnificent
        also: ["Süleyman", "Süleyman I"]
        wikidata: Q8474             # or none
        entry: new                  # new, or existing for a person the book has an entry for
        not_same: []                # each entry of another person that a name of this one matches, with why
        sources:
          - {file: content/<story>/.names-people/britannica.txt, quote: "Süleyman the Magnificent, byname …"}
        forms: ["Süleyman the Magnificent"]     # the form a quote writes, where none writes the title itself

- The writer's work: an entry folder for each new person, and the name bound in its page.
- The image finder's list, `.plan/glossary/people-images.yaml`.

What is counted here is what can be counted: fields, paragraphs, images, people on a page and in a story, one
binding a story, one identifier for one entry, and that the picker answered each earlier page and the namer each
matching name. Whether an answer holds, whether a paragraph says why the person matters, and whether a person is
one the story rests on are read by a reviewer, never by this code.

kitap holds the two limits in its build too (src/sozluk.mjs): two people bound on a page, five in a story."""

import re

from . import native

from .disk import digest, load, read_yaml, written
from .glossary import (BINDING, ID, IMAGE, LANGUAGE, OTHER_LINK, Entries, EntryImages, Terms, entries_dir, kind_of,
                       names, pages, people_names_file, root, text_of)

PER_STORY = 5
PER_PAGE = 2
PARAGRAPHS = 5
WORDS = 400
IMAGES = 2
ROLE = 80
# The mark that once stood before the life part of a person's text. It is no longer written: a person's text
# tells the life once, in order of time, and has no part to mark. A text that still holds it is written again.
LIFE = "<!-- life -->"
COMMENT = "<!--"
PICKED = ("name", "who", "why", "page", "word")
NAMED = ("name", "id", "title", "wikidata", "entry")
WIKIDATA = re.compile(r"Q[1-9][0-9]*\Z")
# what a block of a person's text may not start with: a second heading, a list, a quote
# A list's mark counts with its space: "*The Tale of the Heike* tells" is a paragraph.
# the folder the namer's sources are fetched into, and the list of their addresses, both in the story's folder
FETCHED, URLS = ".names-people", "names-people.urls"
REFUSED = re.compile(r"(#|- |\* |>|[0-9]+\. )")
# A heading in other clothes: a line that is bold from end to end, and a line with a rule of = or - under it.
# The form is counted, and no word of it is read.
BOLD = re.compile(r"(\*\*|__)(?:(?!\1).)+\1\Z")
RULE = re.compile(r"(=+|-+)\Z")
_LINK = re.compile(r"\[([^\]]+)\]\([^)\s]+\)")


def writes(text, word):
    """True where a text writes a word as a whole word. A word after a dash is part of another word: `Shirakawa`
    is not written by `Go-Shirakawa`, who is another emperor."""
    return bool(word) and re.search(rf"(?<![\w-]){re.escape(word)}(?!\w)", text) is not None


def plain(text):
    """A text with each link read as its words: what a reader sees."""
    return _LINK.sub(r"\1", text)


def outside_links(text, own=None):
    """A text without the words of its links: a link to a marker, and each bound word. A word inside a link cannot
    be bound. The binding to `own`, the person's own entry, reads as its word: so a list that is checked again
    after its name was bound still finds the name where it bound it."""
    return OTHER_LINK.sub(" ", BINDING.sub(lambda m: m.group(1) if own and m.group(2) == own else " ", text))


def blocks(text):
    """The blocks of a person's text, each as (kind, block): what stands between empty lines. A block that is one
    `@image` line is an image, a block that opens a comment is a comment, and every other block is a paragraph."""
    found = []
    for block in (b.strip() for b in re.split(r"\n\s*\n", text)):
        if not block:
            continue
        lines = block.splitlines()
        if len(lines) == 1 and IMAGE.match(block):
            found.append(("image", block))
        elif block.startswith(COMMENT):
            found.append(("comment", block))
        else:
            found.append(("paragraph", block))
    return found


def text_lacks(text, id):
    """What a person's text lacks by its blocks, a line each, without the name of the person."""
    found = blocks(text)
    kinds = [kind for kind, _ in found]
    paragraphs = [block for kind, block in found if kind == "paragraph"]
    lacks = []
    for block in paragraphs:
        first = block.splitlines()[0]
        lines = [line.strip() for line in block.splitlines()]
        if REFUSED.match(first) or (len(lines) == 1 and BOLD.match(lines[0])) or RULE.match(lines[-1]):
            lacks.append(f"no block that starts as a heading, a list or a quote: `{first[:40]}`. A person's text "
                         "is paragraphs and `@image` lines, and nothing else")
        elif any(IMAGE.match(line) for line in block.splitlines()):
            lacks.append(f"an `@image` line that stands alone, with an empty line before and after it: "
                         f"`{first[:40]}`")
    if not 1 <= len(paragraphs) <= PARAGRAPHS:
        lacks.append(f"1 to {PARAGRAPHS} paragraphs, not {len(paragraphs)}")
    images = [IMAGE.match(block).group(1) for kind, block in found if kind == "image"]
    # An entry with no image is allowed: a person with no picture the book may use still has an entry.
    if len(images) > IMAGES:
        lacks.append(f"{IMAGES} images at most, each a line `@image <name>`, not {len(images)}")
    elif images and (images[0] != f"{id}-portrait" or kinds[:2] != ["paragraph", "image"]):
        lacks.append(f"its first image after its first paragraph, as the line `@image {id}-portrait`")
    comments = text.count(COMMENT)
    if comments:
        lacks.append(f"no comment, and it has {comments}: the mark `{LIFE}` is no longer used. Write the text again "
                     "in the shape the rules give now: why the person matters, then the life once, in order of "
                     "time")
    words = sum(len(block.split()) for block in paragraphs)
    if words > WORDS:
        lacks.append(f"{WORDS} words at most, not {words}")
    return lacks


def book_people(story):
    """The `entry.yaml` of each person the book has an entry for, by the entry's id."""
    held = entries_dir(story)
    folders = sorted(f for f in held.iterdir() if f.is_dir()) if held.is_dir() else []
    found = {}
    for folder in folders:
        if kind_of(folder) == "person":
            found[folder.name] = load(folder / "entry.yaml")
    return found


def reviewed(story, id):
    """True for an entry that passed its review. It is read from the disk: the book's names of entry images hold
    the entry's `<id>-portrait`, which Winslow writes only after the review of the entry passed."""
    return f"{id}-portrait" in names(story)


def stories(story):
    """The folder of each story of the book that has a names file of its people, this story among them."""
    return sorted(file.parents[2] for file in story.parent.glob("*/.plan/glossary/people-names.yaml"))


def strings(value):
    """The strings of a list, as a list: nothing for any other value."""
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


class People:
    """The picker's list. It holds no state: every answer is read from the story's folder."""

    digest = staticmethod(digest)

    def __init__(self, story):
        self.story = story
        self.file = story / ".plan" / "glossary" / "people.yaml"

    @property
    def name(self):
        return str(self.file.relative_to(self.story))

    def read(self):
        """The people of the list that are mappings, or nothing where the file is missing or is no list."""
        data = load(self.file)
        return [p for p in data if isinstance(p, dict)] if isinstance(data, list) else []

    def names(self):
        return [str(p["name"]) for p in self.read() if p.get("name")]

    def book_names(self):
        """The names of the book's own list of people for this story, or None where the book keeps none. A book
        that has such a list gives it here, and a picked person is then one of it."""
        return None

    def known_as(self, name):
        """Every name the book's own list gives a person, the name itself first. A book with such a list gives
        the others here, and the picker then answers for each earlier page that writes any of them."""
        return [name]

    def nobody(self):
        """True where the list is written and names nobody: a story may rest on no one person."""
        data, problem = read_yaml(self.file) if self.file.is_file() else (None, None)
        return not problem and isinstance(data, list) and not data

    def fingerprint(self):
        """The fingerprint of the picker's work: the list."""
        return self.digest(paths=[self.file])

    def ids(self):
        """The entry id the names file gives each person, by the person's name: nothing before the names are
        settled."""
        data = load(people_names_file(self.story))
        return {str(p["name"]): str(p["id"]) for p in data if isinstance(p, dict) and p.get("name") and p.get("id")} \
            if isinstance(data, list) else {}

    def lacks(self):
        """What the list lacks, a line each."""
        if not self.file.is_file():
            return [f"{self.name} is not written"]
        data, problem = read_yaml(self.file)
        if problem or not isinstance(data, list):
            return [f"{self.name} as a list{f', not: {problem}' if problem else ''}"]
        found, ids, known = pages(self.story), self.ids(), self.book_names()
        order = list(found)
        texts = {page: text_of(folder).read_text() if text_of(folder).is_file() else ""
                 for page, folder in found.items()}
        lacks, seen, on_page = [], set(), {}
        if len(data) > PER_STORY:
            lacks.append(f"{PER_STORY} people at most in a story, not {len(data)}")
        for number, person in enumerate(data, 1):
            if not isinstance(person, dict):
                lacks.append(f"the entry {number} of the list: a mapping")
                continue
            name = str(person.get("name") or "")
            said = f"the person `{name}`" if name else f"the entry {number} of the list"
            lacks += [f"{said}: its `{field}`" for field in PICKED if not person.get(field)]
            if name in seen:
                lacks.append(f"{said}: one entry in the list, since a person is bound on one page of a story")
            seen.add(name)
            if name and known is not None and name not in known:
                lacks.append(f"{said}: a name of the book's list of people for this story, letter for letter")
            earlier = person.get("earlier")
            if not isinstance(earlier, list):
                lacks.append(f"{said}: its `earlier` as a list, empty where no earlier page writes the word")
                earlier = []
            page, word = str(person.get("page") or ""), str(person.get("word") or "")
            if not page or not word:
                continue
            if page not in found:
                lacks.append(f"{said}: a page of the story, not `{page}`")
                continue
            on_page.setdefault(page, []).append(name)
            if not writes(outside_links(texts[page], ids.get(name)), word):
                lacks.append(f"{said}: a word the text of `{page}` writes outside every link, not `{word}`. Where "
                             "the page writes the name only inside a link, the next page that writes it plain "
                             "binds it, or the person is not listed")
            at = order.index(page)
            answered = {}
            for answer in earlier:
                if not isinstance(answer, dict) or not answer.get("page") or not answer.get("why"):
                    lacks.append(f"{said}: each entry of `earlier` as a page and a why")
                elif str(answer["page"]) not in order[:at]:
                    lacks.append(f"{said}: under `earlier` a page of the story that comes before `{page}`, not "
                                 f"`{answer['page']}`")
                else:
                    answered[str(answer["page"])] = answer["why"]
            # Every earlier page that writes the word, or a name the book's list gives the person, is answered
            # for. Whether the answer holds is the reviewer's.
            called = list(dict.fromkeys([word, *self.known_as(name)]))
            for before in order[:at]:
                first = next((form for form in called if writes(plain(texts[before]), form)), None)
                if first and before not in answered:
                    lacks.append(f"{said}: the page `{before}` comes before `{page}` and writes `{first}`: name "
                                 "it under `earlier`, with why it does not bind the name")
            if answered:
                # moved off an earlier page: that page names the person, so no second page is asked for
                continue
            later = person.get("later")
            if not isinstance(later, dict) or not later.get("page") or not later.get("word"):
                lacks.append(f"{said}: its `later`, a later page that names the person and the word it writes: "
                             "nobody who appears on one page only is listed")
            elif str(later["page"]) not in order[at + 1:]:
                lacks.append(f"{said}: under `later` a page of the story that comes after `{page}`, not "
                             f"`{later['page']}`")
            elif not writes(plain(texts[str(later["page"])]), str(later["word"])):
                lacks.append(f"{said}: under `later` a word the text of `{later['page']}` writes, not "
                             f"`{later['word']}`")
        lacks += [f"the page `{page}`: {PER_PAGE} people at most, with no exception, not {len(here)}: "
                  f"{', '.join(here)}. The page keeps the two it needs most, and each other is bound on the next "
                  "page that names them, or is not listed" for page, here in on_page.items() if len(here) > PER_PAGE]
        return lacks


class PeopleNames:
    """The namer's file: what each picked person is called and who they are. It holds no state."""

    people_kind = People
    digest = staticmethod(digest)

    def __init__(self, story):
        self.story, self.people = story, self.people_kind(story)
        self.file = people_names_file(story)

    @property
    def name(self):
        return str(self.file.relative_to(self.story))

    def read(self):
        data = load(self.file)
        return [p for p in data if isinstance(p, dict)] if isinstance(data, list) else []

    def by_name(self):
        return {str(p["name"]): p for p in self.read() if p.get("name")}

    def ids(self):
        return [str(p["id"]) for p in self.read() if p.get("id")]

    def fingerprint(self):
        """The fingerprint of the namer's work: the file."""
        return self.digest(paths=[self.file])

    # the sources ------------------------------------------------------------------------------------------------

    def quote_stands(self, file, quote):
        """True where the quote stands in the file, with any run of white space read as one space. A book that
        holds a quote against its file in another way gives its own."""
        squeeze = lambda text: " ".join(text.split())  # noqa: E731
        return squeeze(quote) in squeeze(file.read_text(errors="replace"))

    def unfetched(self):
        """The sources the names file names in the folder of fetched sources, where this checkout has no such
        folder though the list of their addresses is there: a fresh clone or a worktree, since the folder is not
        committed. Fetching is a command and no agent's judgment, so a task blocks on it with the line and asks
        no namer. A folder that is there and lacks a file is the namer's to put right."""
        folder, urls = self.story / FETCHED, self.story / URLS
        if folder.is_dir() or not urls.is_file():
            return []
        book = root(self.story).resolve()
        files = [source.get("file") for person in self.read() for source in person.get("sources") or []
                 if isinstance(person.get("sources"), list) and isinstance(source, dict)]
        return list(dict.fromkeys(file for file in files if isinstance(file, str)
                                  and (book / file).resolve().is_relative_to(folder.resolve())))

    def fetch_line(self):
        """The line a task blocks with while the sources are not fetched. A book names its own command."""
        return (f"the sources of the people's names are not in this checkout: fetch the addresses of "
                f"content/{self.story.name}/{URLS} into content/{self.story.name}/{FETCHED}/ with the book's "
                "command for sources")

    def source_lacks(self, said, person):
        """What the sources of one person lack, a line each: at least one, each a file the book holds and a quote
        that stands in it, and for a new person a quote that writes the title."""
        sources, book = person.get("sources"), root(self.story).resolve()
        if not isinstance(sources, list) or not sources:
            return [f"{said}: at least one source, a file and a quote: no name comes from memory"]
        lacks, quotes = [], []
        for source in sources:
            if not isinstance(source, dict) or not all(isinstance(source.get(key), str) and source[key].strip()
                                                       for key in ("file", "quote")):
                lacks.append(f"{said}: each of its sources as a file and a quote")
                continue
            file = (book / source["file"]).resolve()
            if not file.is_relative_to(book) or not file.is_file():
                lacks.append(f"{said}: a file the book holds, from the book's folder, not `{source['file']}`")
            elif not self.quote_stands(file, source["quote"]):
                lacks.append(f"{said}: its quote of `{source['file']}` does not stand in that file: copy the "
                             "sentence as the file has it")
            else:
                quotes.append(source["quote"])
        # As the terms of a language do it: a quote is kept as its file has it, and the form it writes stands
        # under `forms` where it is not the title's own letters, "Süleyman the Magnificent" for "Suleiman the
        # Magnificent". Whether that form is the title's is the reviewer's reading, and no question for code.
        title = person.get("title")
        written = [form for form in (title, *strings(person.get("forms"))) if isinstance(form, str) and form]
        if person.get("entry") == "new" and written and not lacks \
                and not any(form in quote for quote in quotes for form in written):
            lacks.append(f"{said}: a quote that writes the title `{title}`, letter for letter, or a form of it "
                         "that stands under `forms` as the quote has it")
        return lacks

    def native_lacks(self, said, person):
        """What the person's own form of the name lacks in the line of a new person, a line each: the field, its
        shape and script (sozluk.native), and its source, a file the book holds with a quote that stands in it
        and writes the form letter for letter. `none` has its reason, which the reviewer reads. An existing
        person has the field in the entry, which is the first story's."""
        if "native" not in person:
            return [f"{said}: its `native`, the name as the person's own world wrote it, with `text`, `lang`, "
                    "`file` and `quote`, or `native: none` with a `native_why`. Only this field is asked: the "
                    "rest of the line stands"]
        value = person["native"]
        lacks = [f"{said}: {line}" for line in native.shape_lacks(value, LANGUAGE, person.get("title"),
                                                                 strings(person.get("also")))]
        if value == native.NONE:
            why = person.get("native_why")
            if not (isinstance(why, str) and why.strip()):
                lacks.append(f"{said}: a `native_why`, a line that says why there is no such form, for the reviewer")
            return lacks
        if lacks or not isinstance(value, dict):
            return lacks
        file, quote, book = value.get("file"), value.get("quote"), root(self.story).resolve()
        if not all(isinstance(part, str) and part.strip() for part in (file, quote)):
            return [f"{said}: the source of `native`, as `file` and `quote` beside `text` and `lang`"]
        path = (book / file).resolve()
        if not path.is_relative_to(book) or not path.is_file():
            lacks.append(f"{said}: `native.file` as a file the book holds, from the book's folder, not `{file}`")
        elif not self.quote_stands(path, quote):
            lacks.append(f"{said}: the quote of `native` does not stand in `{file}`: copy the sentence as the "
                         "file has it")
        if value["text"] not in quote:
            lacks.append(f"{said}: a quote of `native` that writes `{value['text']}`, letter for letter")
        return lacks

    # who is who -------------------------------------------------------------------------------------------------

    def claimed(self):
        """The ids that another story's names file gives as `new`: the entry is that story's own."""
        found = set()
        for other in stories(self.story):
            if other.resolve() == self.story.resolve():
                continue
            data = load(people_names_file(other))
            found |= {str(p.get("id")) for p in data if isinstance(p, dict) and p.get("entry") == "new"} \
                if isinstance(data, list) else set()
        return found

    def told_apart(self):
        """The pairs of ids that another story's names file tells apart under `not_same`, each as (its person,
        the other). An answer holds from both sides: where a later story said its vizier is not this story's
        prince, this story's finished names are not asked the same question about the vizier's new entry."""
        pairs = set()
        for other in stories(self.story):
            data = load(people_names_file(other))
            for line in data if isinstance(data, list) and other.resolve() != self.story.resolve() else []:
                answers = line.get("not_same") if isinstance(line, dict) else None
                pairs |= {(str(line.get("id")), str(a.get("id"))) for a in answers
                          if isinstance(a, dict) and a.get("id") and a.get("why")} \
                    if isinstance(answers, list) else set()
        return pairs

    def identity_lacks(self, said, person, held, claimed, lines=None):
        """What tells one person from another, for one line of the file: each an exact comparison. A name cannot
        tell: two people share one, and one person has two."""
        lacks, id = [], str(person.get("id") or "")
        wikidata, kind = str(person.get("wikidata") or ""), person.get("entry")
        folder = entries_dir(self.story) / id
        mine = held.get(id)
        mine = mine if isinstance(mine, dict) else None
        # an entry of the book that has this person's identifier is this person's entry
        same = [other for other, meta in held.items() if other != id and wikidata != "none"
                and isinstance(meta, dict) and str(meta.get("wikidata") or "") == wikidata]
        lacks += [f"{said}: the book's entry `{other}` has the identifier {wikidata}, so it is this person: give "
                  f"`id: {other}` and `entry: existing`, and no second folder" for other in same]
        if kind == "existing":
            if mine is None:
                lacks.append(f"{said}: an entry folder of the book that says `kind: person`, "
                             f"content/shared/glossary/{id}/, or `entry: new`")
            else:
                if str(mine.get("wikidata") or "") != wikidata:
                    lacks.append(f"{said}: the identifier of the entry `{id}`, {mine.get('wikidata')}, not "
                                 f"{wikidata}: an existing entry keeps its own")
                if mine.get("title") != person.get("title"):
                    lacks.append(f"{said}: the title of the entry `{id}`, `{mine.get('title')}`: an existing "
                                 "entry keeps its own")
                if not reviewed(self.story, id):
                    lacks.append(f"{said}: the entry `{id}` has not passed its review yet, since the book's "
                                 f"images.yaml holds no `{id}-portrait`: the glossary of the story that made it "
                                 "is finished first")
        elif kind == "new" and (folder / "entry.yaml").is_file():
            # The disk cannot say "before the writer starts", and every round checks this again. So who owns an
            # entry is a fact of the disk: the one story whose names file gives the id as `new`. A folder under
            # this story's new id is its own writer's work. Any other folder is another entry: one of a term,
            # or one another story made.
            if mine is None:
                lacks.append(f"{said}: an id no entry of the book has: `{id}` is the entry of a term")
            elif id in claimed:
                lacks.append(f"{said}: the book has the entry `{id}`, which another story made: `entry: "
                             "existing` where it is this person, and another id where it is not")
            elif mine.get("wikidata") and str(mine["wikidata"]) != wikidata:
                # a folder whose writer has not come to the identifier yet says nothing against the name
                lacks.append(f"{said}: the folder `{id}` holds the identifier {mine.get('wikidata')}, not "
                             f"{wikidata}: another id, or `entry: existing` where it is this person")
        # a matching name is answered: the same person, or another one with the reason
        answers = person.get("not_same")
        answered = {str(a.get("id")) for a in answers if isinstance(a, dict) and a.get("id") and a.get("why")} \
            if isinstance(answers, list) else set()
        if isinstance(answers, list) and len(answered) < len(answers):
            lacks.append(f"{said}: each entry of `not_same` as an id and a why")
        mine_names = {person.get("name"), person.get("title"), *strings(person.get("also"))} - {None, ""}
        answered |= {theirs for theirs, mine_id in self.told_apart() if mine_id == id}
        for other, meta in {**(lines or {}), **held}.items():
            if other == id or other in answered or not isinstance(meta, dict):
                continue
            theirs = {meta.get("title"), *strings(meta.get("also"))} - {None, ""}
            match = sorted(str(name) for name in mine_names & theirs)
            if match and other not in held:
                lacks.append(f"{said}: the person `{other}` of this file is called `{match[0]}` too. Where the "
                             f"two are one person, the picker's list names them once. Where they are two, answer "
                             f"under `not_same` with `id: {other}` and why")
            elif match:
                lacks.append(f"{said}: the book's entry `{other}` is called `{match[0]}` too. Where it is this "
                             f"person, give `id: {other}` and `entry: existing`. Where it is another, answer "
                             f"under `not_same` with `id: {other}` and why")
        return lacks

    def lacks(self):
        """What the names file lacks, a line each."""
        if not self.file.is_file():
            # a list that names nobody asks no namer for a file of nobody
            return [] if self.people.nobody() else [f"{self.name} is not written"]
        data, problem = read_yaml(self.file)
        if problem or not isinstance(data, list):
            return [f"{self.name} as a list{f', not: {problem}' if problem else ''}"]
        picked, terms = self.people.names(), set(Terms(self.story).ids())
        held, claimed = book_people(self.story), self.claimed()
        # Two people of this one story may share a name too. Their folders do not stand before the writer, so
        # each line of the file is read as an entry of the book would be: the answer is asked before anything
        # is written, and not one round after.
        lines = {str(person["id"]): {"title": person.get("title"), "also": person.get("also")}
                 for person in data if isinstance(person, dict) and person.get("id")}
        lacks, seen, ids = [], set(), set()
        for number, person in enumerate(data, 1):
            if not isinstance(person, dict):
                lacks.append(f"the entry {number} of the file: a mapping")
                continue
            name, id = str(person.get("name") or ""), str(person.get("id") or "")
            said = f"the person `{name}`" if name else f"the entry {number} of the file"
            lacks += [f"{said}: its `{field}`" for field in NAMED if not person.get(field)]
            lacks += [f"{said}: its `{field}` as a list, empty where there is none" for field in ("also", "not_same")
                      if not isinstance(person.get(field), list)]
            if name and name not in picked:
                lacks.append(f"{said}: no person of the picker's list has this name, letter for letter: take the "
                             "line out")
            if name in seen:
                lacks.append(f"{said}: one line in the file")
            seen.add(name)
            if id and not ID.match(id):
                lacks.append(f"{said}: an id of lowercase letters, digits and dashes")
            if id and id in ids:
                lacks.append(f"{said}: an id of its own: `{id}` stands twice in the file")
            ids.add(id)
            if id and id in terms:
                lacks.append(f"{said}: an id that is no term of the story's list: `{id}` is one")
            wikidata, kind = person.get("wikidata"), person.get("entry")
            if wikidata and not (wikidata == "none" or WIKIDATA.match(str(wikidata))):
                lacks.append(f"{said}: `wikidata` as Q and digits, or none, not `{wikidata}`")
            if kind and kind not in ("new", "existing"):
                lacks.append(f"{said}: `entry` as new or existing, not `{kind}`")
            title = person.get("title")
            if name and title and name != title and name not in strings(person.get("also")):
                lacks.append(f"{said}: the story's name `{name}` under `also`, since it is not the title")
            lacks += self.source_lacks(said, person)
            if kind == "new":
                lacks += self.native_lacks(said, person)
            if id and wikidata and kind in ("new", "existing"):
                lacks += self.identity_lacks(said, person, held, claimed, lines)
        lacks += [f"the person `{name}` of the picker's list: its line in the file" for name in picked
                  if name not in seen]
        # no two person entries of the book have one identifier, whoever made them
        by_item = {}
        for id, meta in held.items():
            item = str(meta.get("wikidata") or "none") if isinstance(meta, dict) else "none"
            if item != "none":
                by_item.setdefault(item, []).append(id)
        lacks += [f"the book has {len(same)} entries with the identifier {item}: {', '.join(same)}. One person "
                  "has one entry: report it to the owner" for item, same in by_item.items() if len(same) > 1]
        return lacks

    def table(self):
        """The people as their names are settled, a line each, for a report: each person with the story's name,
        the title, the id, why, the page, new or existing, and each `earlier` and `not_same` answer."""
        picked, lines = {str(p.get("name")): p for p in self.people.read()}, []
        for person in self.read():
            name = str(person.get("name"))
            pick = picked.get(name, {})
            lines.append(f"{name} -> {person.get('title')} ({person.get('id')}, {person.get('wikidata')}, "
                         f"{person.get('entry')})")
            lines.append(f"    who: {pick.get('who')}")
            lines.append(f"    why: {pick.get('why')}")
            lines.append(f"    bound on: {pick.get('page')}, as `{pick.get('word')}`")
            lines += [f"    not bound on {a.get('page')}: {a.get('why')}" for a in pick.get("earlier") or []
                      if isinstance(a, dict)]
            lines += [f"    not the same as {a.get('id')}: {a.get('why')}" for a in person.get("not_same") or []
                      if isinstance(a, dict)]
        return lines


class PersonEntries(Entries):
    """The people's writer's work: the entry of each new person, and the name of each person bound in its page."""

    names_kind = PeopleNames

    def __init__(self, story):
        super().__init__(story)
        self.names = self.names_kind(story)
        self.people = self.names.people

    def persons(self):
        """Each person of the picker's list that the names file names, with the fields of both."""
        named = self.names.by_name()
        return [{**person, **named[str(person.get("name"))]} for person in self.people.read()
                if str(person.get("name")) in named and named[str(person.get("name"))].get("id")]

    def folders(self):
        """The entry folder of each person of the story, by its id."""
        held = entries_dir(self.story)
        return {str(p["id"]): held / str(p["id"]) for p in self.persons()}

    def new_folders(self):
        """The folders this story's writer writes: those of its new people. An existing entry is another
        story's, and nobody changes it in a run but for one more name under `also`."""
        held = entries_dir(self.story)
        return {str(p["id"]): held / str(p["id"]) for p in self.persons() if p.get("entry") == "new"}

    def own_bound(self):
        """What the story's texts bind to people, by the page's id: the complement of the terms' own."""
        theirs = self.theirs()
        found = {page: [pair for pair in here if pair[1] in theirs] for page, here in self.bound().items()}
        return {page: here for page, here in found.items() if here}

    def identity(self):
        """What a story holds of an entry it did not write, by the entry's id: its kind, its names and its
        identifier. Its text is the first story's, and no second review reads it again."""
        found = {}
        for p in self.persons():
            if p.get("entry") == "new":
                continue
            meta = load(entries_dir(self.story) / str(p["id"]) / "entry.yaml")
            meta = meta if isinstance(meta, dict) else {}
            found[str(p["id"])] = {key: meta.get(key) for key in ("kind", "title", "also", "wikidata")}
        return found

    def fingerprint(self):
        """The fingerprint of the writer's work: the names the story's texts bind to people, the entry.yaml and
        the text of each new person's entry, and the identity of each existing one."""
        paths = [path for folder in self.new_folders().values() for path in (folder / "entry.yaml", text_of(folder))]
        return self.digest({"bound": self.own_bound(), "existing": self.identity()}, paths)

    def entry_lacks(self, person):
        """What the entry of a new person lacks, a line each."""
        id = str(person["id"])
        said, folder = f"the person `{id}`", entries_dir(self.story) / id
        meta, problem = read_yaml(folder / "entry.yaml") if (folder / "entry.yaml").is_file() else (None, None)
        lacks = []
        if not isinstance(meta, dict):
            lacks.append(f"{said}: its entry.yaml{f', which does not parse: {problem}' if problem else ''}")
        else:
            if meta.get("kind") != "person":
                lacks.append(f"{said}: `kind: person` in entry.yaml")
            lacks += [f"{said}: `{key}` in entry.yaml as the names file gives it, `{person.get(key)}`"
                      for key in ("title", "wikidata") if str(meta.get(key) or "") != str(person.get(key) or "")]
            also = strings(meta.get("also"))
            lacks += [f"{said}: the name `{name}` under `also` in entry.yaml, as the names file gives it"
                      for name in strings(person.get("also")) if name not in also]
            lacks += [f"{said}: its `{part}` in entry.yaml" for part in ("born", "role", "sources")
                      if not meta.get(part)]
            died, living = bool(meta.get("died")), meta.get("living") is True
            if died == living:
                lacks.append(f"{said}: one of `died` and `living: true` in entry.yaml, never both and never "
                             "neither")
            role = meta.get("role")
            if isinstance(role, str) and len(role) > ROLE:
                lacks.append(f"{said}: a `role` of {ROLE} characters at most, not {len(role)}")
            lacks += [f"{said}: `{key}` in entry.yaml as a line of words, in quotes" for key in ("born", "died", "role")
                      if meta.get(key) and not isinstance(meta[key], str)]
            # The person's own form of the name, as the names file gives it and not one letter else. Its shape
            # and its script are the namer's check: a fault there is no writer's to put right.
            wanted = native.held(person.get("native"))
            if "native" in person and meta.get("native") != wanted:
                lacks.append(f"{said}: `native` in entry.yaml as the names file gives it, `{wanted}`, with `text` "
                             "and `lang` alone")
        if not written(text_of(folder)):
            lacks.append(f"{said}: its text, text/{LANGUAGE}.md")
        else:
            lacks += [f"{said}: {line}" for line in text_lacks(text_of(folder).read_text(), id)]
            twice = native.repeats(text_of(folder).read_text(), person.get("native"))
            if twice:
                lacks.append(f"{said}: a text that does not write `({person['native']['text']})`: the book shows "
                             f"that form beside the title, and the text has it {twice} times")
        return lacks

    def orphans(self):
        """The folders of people that no story's names file gives by its id, that passed no review and hold no
        stamp of a translation: what a pick that was changed leaves behind. Any other folder that no list names
        is left alone and counted nowhere: it may hold reviewed work, and is the owner's to decide on."""
        named, held = set(), entries_dir(self.story)
        for other in stories(self.story):
            data = load(people_names_file(other))
            named |= {str(p.get("id")) for p in data if isinstance(p, dict)} if isinstance(data, list) else set()
        return [id for id in book_people(self.story) if id not in named and not reviewed(self.story, id)
                and not (held / id / "i18n" / "stamps").is_dir()]

    def lacks(self):
        """What the people's entries and bindings lack, a line each."""
        lacks, bound, held = [], self.own_bound(), entries_dir(self.story)
        wanted = {}
        for person in self.persons():
            id, page, word, name = (str(person.get(key) or "") for key in ("id", "page", "word", "name"))
            if person.get("entry") == "new":
                lacks += self.entry_lacks(person)
            meta = load(held / id / "entry.yaml")
            if isinstance(meta, dict) and name != meta.get("title") and name not in strings(meta.get("also")):
                lacks.append(f"the person `{id}`: the story's name `{name}` under `also` in its entry.yaml, "
                             "since it is not the entry's title")
            # The page is the list's, and it binds the person once. Which words of that page carry the link is
            # the writer's choice and then the reviewer's: so a reviewer that moves the link to another word of
            # the page changes nothing of the picker's list, and opens no review of it.
            wanted.setdefault(page, []).append(id)
            here = [to for _, to in bound.get(page, [])].count(id)
            if here != 1:
                lacks.append(f"the person `{id}`: the name bound once in the text of `{page}`, [{word}](#{id}), "
                             f"not {here} times")
        for page, here in bound.items():
            lacks += [f"the page `{page}`: [{word}](#{id}) is no person of the list on this page: a person is "
                      "bound once a story, on the page the list names" for word, id in here
                      if id not in wanted.get(page, [])]
        lacks += [f"the folder content/shared/glossary/{id}/ is a person no story's list names: delete it"
                  for id in self.orphans()]
        return lacks


class PersonImages(EntryImages):
    """The images of the story's people, as their image finder lists them: `.plan/glossary/people-images.yaml`.
    A person the book already has is asked for nothing: the book's names hold its images."""

    entries_kind = PersonEntries
    list_name = "people-images.yaml"
    tried = 3

    def asked(self):
        """The terms' rule, and one more: a name the book's names give `none` that this story's list has no
        row for. Such a `none` was written for a text that showed no image, and no finder ever looked: a line
        `@image` that the text has gained since reaches the finder. A `none` the finder answered has its row,
        with what was tried, and is not asked again."""
        held, rows = names(self.story), {str(row["placeholder"]) for row in self.rows()}
        own = set()
        # Only an entry this story made: the `none` of another story's entry was that story's to answer.
        for folder in self.entries.new_folders().values():
            if text_of(folder).is_file():
                own |= {block.split()[1] for kind, block in blocks(text_of(folder).read_text()) if kind == "image"}
        again = [name for name in self.placeholders() if name in own and held.get(name) == "none"
                 and name not in rows]
        return [*super().asked(), *again]

    def bare(self):
        """`<id>-portrait` of each new person whose text shows no image at all. No finder is asked for such a
        name. It is still written into the book's names, as `none`, once the review passed: that line is how a
        second story reads that the entry is reviewed (`reviewed`)."""
        found = []
        for id, folder in self.entries.new_folders().items():
            text = text_of(folder)
            if text.is_file() and not any(kind == "image" for kind, _ in blocks(text.read_text())):
                found.append(f"{id}-portrait")
        return found

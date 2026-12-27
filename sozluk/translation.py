"""The translation of a story's glossary: its entries as a unit of lisan, and the tasks that work on it, each on a
task of lisan. A book's one workflow `translation` takes them up beside the tasks of the story's pages
(book/workflows/translation/ is a copy to start from):

    from lisan import tasks
    from sozluk import translation

    class TranslateEntriesCloudflare(translation.TranslateEntriesCloudflareTask, BookTask):
        dependencies = ReadBudget

    class Stamp(tasks.StampTask, BookTask):
        dependencies = ("ReviewTranslation", "ReviewEntriesTranslation", CheckTranslation)

They run in that workflow, and not in `glossary`, because kitap's stamp of a story stamps the story and every
entry it shows in one run: so one stamp waits for the review of the pages and for the review of the entries.

What differs from a story's pages:

- An entry is a folder of the book, `content/shared/glossary/<id>/`, with one text. Its stamps and the record of
  what a model wrote of it lie in that folder, not in a story's: so a second story that binds the entry sees
  whether its translation was reviewed.
- An entry's title is the term the language uses. The task `find-entry-terms` of the run asks an agent to look
  it up in sources of the language and to write it into `i18n/terms/<lang>.yaml`, before any entry is drafted
  or translated. A term the agent cannot find is written `unsourced`: that entry is held back, nobody
  translates it, it stops nothing else, and the site shows it in English.
- The word of each term is bound in the translated text of its page. Which word takes the link is a choice of
  meaning, so it is always an agent's work, whoever wrote the texts.

The unit reads the two lists of a story's glossary alike: its terms, `.plan/glossary/terms.yaml`, and its people,
`.plan/glossary/people.yaml` with the names file beside it (sozluk.people). A person's entry has three strings
more: the fixed line.

The tasks are no part of a run while the story has neither list."""

import hashlib
import json
import re
from pathlib import Path

from lisan import AGENTS as LISAN_AGENTS
from lisan import constraints, links, tasks
from lisan.constraints import first, fingerprint
from lisan.pages import StoryPages, kitap_rules
from lisan.tasks import GUIDES, gate, shown
from lisan.unit import Text, Unit
from winslow import Producer

from . import AGENTS, native
from .disk import load, read_yaml
from .glossary import BINDING, IMAGE, Terms, names, pages, text_of
from .people import PeopleNames, strings

# the book's own rules for a glossary's translation, from the book's folder, read after the shared ones
BOOK_RULES = "agents/glossary-translation.md"
# The kinds kitap's check gives a catalogue with an empty value, and a text whose glossary ids differ from its
# English.
CATALOGUE, BINDINGS = "catalogue", "terms"
TITLE = "entry.title"
# the fixed line of a person, each a string every language translates: "about 1470" is English
PERSON = ("born", "died", "role")


class GlossaryEntries(Unit):
    """The entries of one story's glossary: each term of `content/<story>/.plan/glossary/terms.yaml` and each
    person of `.plan/glossary/people.yaml` that has its English entry. It keeps nothing: every answer is read
    from the disk when it is asked."""

    # the names file of a story's people: a book with its own reading of it names that class
    names_kind = PeopleNames

    what = "an entry of a book's glossary"
    # The statuses of a term that was found in the sources of the language: in two of them, or in one.
    found = ("sourced", "single")
    # the sources each status of a term takes, each in a file of its own, and the status of a term that was
    # looked for and not found
    sources_of = {"sourced": 2, "single": 1, "unsourced": 0}
    # the searches an `unsourced` term names under `tried`, at least: "not found" is an answer with its work shown
    tried = 2

    def __init__(self, root, story):
        self.root = Path(root)
        # Its own lock, beside the one of the story's pages. Two stories that share an entry need none between
        # them: a text is laid into its place by a link, which fails where a text stands (lisan.draft).
        self.name = f"{story}-glossary"
        # raises a LookupError where the book has no such story, as the unit of its pages does
        self.pages = StoryPages(self.root, story)
        self.story = self.pages.folder
        self.terms = Terms(self.story)
        self.names = self.names_kind(self.story)
        self.people = self.names.people
        self.entries = self.root / "content" / "shared" / "glossary"

    # the texts ----------------------------------------------------------------------------------------------------

    @property
    def covers_bindings(self):
        """True where the story has a list of its glossary: its terms, or the names of its people. A story that
        binds a word and has neither is not taken: the entries of its bindings would stay in English with no
        task to say so."""
        return self.terms.file.is_file() or self.names.file.is_file()

    def rows(self):
        """Each entry of the story's two lists, a term or a person, with what both have: its id, its English
        title, the page that binds it, and its kind. A person has the other names too. A person is read from
        the picker's list and the names file together, by the name the story writes."""
        found = [{"id": str(term["id"]), "title": term.get("title"), "page": str(term.get("page")), "kind": "term",
                  "also": []} for term in self.terms.read() if term.get("id")]
        named = self.names.by_name()
        for person in self.people.read():
            line = named.get(str(person.get("name")))
            if line and line.get("id"):
                found.append({"id": str(line["id"]), "title": line.get("title"), "page": str(person.get("page")),
                              "kind": "person", "also": strings(line.get("also"))})
        return found

    def ids(self):
        return list(dict.fromkeys(row["id"] for row in self.rows()))

    def person_ids(self):
        return [row["id"] for row in self.rows() if row["kind"] == "person"]

    def unwritten(self):
        """The entries of the lists with no English text yet: none once the workflow `glossary` is done."""
        return [id for id in self.ids() if not text_of(self.entries / id).is_file()]

    def unready(self):
        """A list that cannot be read, or an entry of one with no English text yet. Both are known before any
        call, and a run that met them after the pages would have paid for the pages and could not go on."""
        for file, what in ((self.terms.file, "terms"), (self.people.file, "people"), (self.names.file, "names")):
            if not file.is_file():
                continue
            data, problem = read_yaml(file)
            if problem or not isinstance(data, list):
                return f"{file.relative_to(self.root)} cannot be read as a list of {what}"
        if self.names.file.is_file() != self.people.file.is_file():
            return (f"{self.people.file.relative_to(self.root)} and {self.names.file.relative_to(self.root)} "
                    "come together: the people of the glossary are made first")
        waits = self.unwritten()
        if waits:
            return (f"{len(waits)} entries of the story's glossary have no English text yet, the first is "
                    f"{waits[0]}: the glossary is made first")
        return None

    def at_rest(self, lang):
        """Nothing here for a reviewer of the glossary: the story has no list. Entries that have
        their stamps are not at rest: their words are still bound and read. Nor is a glossary whose every
        entry is held back: `unsourced` is an answer of the finder, and it is read as any other, or one line
        would take a whole glossary past its review."""
        return not self.texts()

    def texts(self):
        """Every entry has the id `text`, the key kitap stamps a folder's own text with, in a home of its own."""
        return [Text("text", text_of(self.entries / id), self.entries / id) for id in self.ids()
                if text_of(self.entries / id).is_file()]

    def default_language(self):
        return self.pages.default_language()

    def listed(self, lang):
        """An entry is shown in the languages of the story that binds it."""
        return self.pages.listed(lang)

    def rules(self, lang):
        return kitap_rules(self.root, lang)

    # the terms ----------------------------------------------------------------------------------------------------

    def terms_file(self, lang):
        return self.root / "i18n" / "terms" / f"{lang}.yaml"

    def _read_terms(self, lang):
        """(the terms file of the language by entry id, why it cannot be read). An empty file holds no term."""
        file = self.terms_file(lang)
        if not file.is_file():
            return None, None
        data, problem = read_yaml(file)
        if data is None and not problem:
            return {}, None
        if problem or not isinstance(data, dict):
            return {}, (f"{file.relative_to(self.root)} cannot be read as a mapping"
                        f"{f': {problem}' if problem else ''}")
        return data, None

    def forms(self, lang):
        """The terms file of the language as it parses, by entry id, or None where the book has none yet.

        A file that cannot be read gives no term, and never raises: then every entry of the story has no key,
        so each is held back, nothing of the glossary is written or stamped, and the finder of the terms is
        asked with the line of `terms_problem`. An error here would end that task with no agent asked, and the
        finder is the one agent that can mend its own file."""
        return self._read_terms(lang)[0]

    def terms_problem(self, lang):
        """Why the terms file of the language cannot be read, as a line, or None."""
        return self._read_terms(lang)[1]

    def term(self, forms, id, lang):
        """(the term the language uses for an entry, None), or (None, the reason why the entry is held back)."""
        where = f"i18n/terms/{lang}.yaml"
        if forms is None:
            return None, f"{id}: {where} is not written"
        if id not in forms:
            return None, f"{id}: it has no term in {where}"
        found = forms[id]
        name = found.get("name") if isinstance(found, dict) else None
        if not isinstance(name, str) or not name.strip() or found.get("status") == "unsourced":
            return None, f"{id}: its term is unsourced in {where}"
        # No task of this package holds a term against its sources. So only a status that whoever looked the
        # term up writes for one they found makes it a term that a model and an agent are given: a name typed
        # with no status, or with any other, holds its entry back.
        if found.get("status") not in self.found:
            return None, (f"{id}: its term has no status of a term that was found, {' or '.join(self.found)}, "
                          f"in {where}")
        return name, None

    def held(self, lang):
        """{Text: reason} of each entry whose term is `unsourced` or has no key in `i18n/terms/<lang>.yaml`. Such
        an entry is not missing, is not drafted and is not asked of the stamp: it stops itself alone. Once its
        term is found the entry is missing again, and the next run works on it."""
        # The texts first: a story with no glossary reads no terms file, so one that cannot be read stops the
        # stories with a glossary alone.
        texts, out = self.texts(), {}
        if not texts:
            return out
        forms = self.forms(lang)
        for text in texts:
            _, reason = self.term(forms, text.home.name, lang)
            if reason:
                out[text] = reason
        return out

    def terms_lacking(self, lang):
        """The ids of the entries with no key in the terms file of the language: nobody has looked their term
        up yet. A key with `unsourced` is an answer, and lacks nothing."""
        texts = self.texts()
        if not texts:
            return []
        forms = self.forms(lang) or {}
        return [text.home.name for text in texts if text.home.name not in forms]

    def term_faults(self, lang):
        """What can be counted of the terms of this story's entries, a line each: a file that can be read, a
        status the file knows, a name where the term was found, the sources its status takes, each a file and
        a quote, and the term in each quote as it is written. Whether a quote stands in its file is the book's
        check, and whether it is of the right thing is a reviewer's reading. The term of an entry of another
        story alone is not read: it is that story's work."""
        texts = self.texts()
        problem = self.terms_problem(lang) if texts else None
        if problem:
            return [f"{problem}: mend the file, and keep each term it holds"]
        forms, where, lines = self.forms(lang) or {}, f"i18n/terms/{lang}.yaml", []
        for id in (text.home.name for text in texts):
            if id not in forms:
                continue
            found = forms[id] if isinstance(forms[id], dict) else {}
            status, name, sources = found.get("status"), found.get("name"), found.get("sources") or []
            if status not in self.sources_of:
                lines.append(f"{id}: its status in {where} is one of {', '.join(self.sources_of)}, not {status}")
                continue
            named = isinstance(name, str) and bool(name.strip())
            if status in self.found and not named:
                lines.append(f"{id}: status {status} takes a name")
            if status not in self.found and len(strings(found.get("tried"))) < self.tried:
                lines.append(f"{id}: status {status} takes what was tried, under `tried`: at least {self.tried} "
                             "searches, each a line, since the entry is then shown in English")
            sources = sources if isinstance(sources, list) else [sources]
            whole = [source for source in sources if isinstance(source, dict)
                     and all(isinstance(source.get(key), str) and source[key].strip() for key in ("file", "quote"))]
            if len(whole) < len(sources):
                lines.append(f"{id}: each of its sources is a file and a quote")
            # Two quotes of one file are one source: the second must be another work's word for the thing.
            count = len({source["file"] for source in whole})
            if count < self.sources_of[status]:
                lines.append(f"{id}: status {status} takes {self.sources_of[status]} sources, each a file of its "
                             f"own, it has {count}")
            # As it is written, letter for letter: whether another form is the same word is no question for
            # code, so the finder writes the form a quote has under `forms`.
            written = [form for form in (name, *(found.get("forms") or [] if isinstance(found.get("forms"), list)
                                                 else [])) if isinstance(form, str) and form.strip()]
            for source in whole if named and status in self.found else []:
                if not any(form in source["quote"] for form in written):
                    lines.append(f'{id}: "{name}" is not in its quote of {source["file"]}: write the form the '
                                 "quote has under forms")
            # `short` is the form the language uses for a person's name alone. It comes from a source too.
            short = found.get("short")
            if short is not None and not (isinstance(short, str) and short.strip()):
                lines.append(f"{id}: `short` is a name, or it is left out")
            elif short and named and status in self.found and not any(short in source["quote"] for source in whole):
                lines.append(f'{id}: its short form "{short}" is in none of its quotes: no form comes from memory')
        return lines

    def awaited(self, lang):
        """The entries whose term nobody looked for yet: the finder of the terms frees them for the model. So
        the gates of lisan hold a later language while they wait, and hold the finder on a day that has no room
        for all of them."""
        waits = set(self.terms_lacking(lang))
        return [text for text in self.texts() if text.home.name in waits]

    def terms_digest(self, lang):
        """A digest of the terms of this story's entries as the file holds them: a term that changes asks for
        its review again."""
        forms = self.forms(lang) or {}
        mine = {id: forms.get(id) for id in (text.home.name for text in self.texts())}
        return hashlib.sha256(json.dumps(mine, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()

    def settled(self, lang):
        """Not while a term was never looked for: an entry with no key is held back, and a held entry leaves
        nothing to do, so without this a story whose terms nobody looked up would be done for good. Nor while
        a term is written wrong: that holds its entry back too, and the finder is asked to put it right."""
        return (not self.terms_lacking(lang) and not self.term_faults(lang) and not self.keys_taken(lang)
                and super().settled(lang))

    def keys_taken(self, lang):
        """The ids of the people whose catalogue is written and lacks its title or a part of the fixed line
        that the English has: a key that was taken away because the writer wrote its English again
        (sozluk.retire). Such a language is not settled, also where every text has its stamp: the key is
        translated and read by the reviewer before the next stamp. It reads files alone."""
        people, found = set(self.person_ids()), []
        for id in self.worked(lang):
            file = self.catalogue(id, lang)
            if id not in people or not file.is_file():
                continue
            # a catalogue with every key taken away holds comments alone, and reads as no mapping
            values, english = load(file), load(self.entries / id / "entry.yaml")
            values = values if isinstance(values, dict) else {}
            if not isinstance(english, dict):
                continue
            nested = values.get("entry") if isinstance(values.get("entry"), dict) else {}
            if any(english.get(part) and not (values.get(f"entry.{part}") or nested.get(part))
                   for part in ("title", *PERSON)):
                found.append(id)
        return found

    def worked(self, lang):
        """The ids of the entries that are not held back, in the list's order."""
        held = {text.home.name for text in self.held(lang)}
        return [text.home.name for text in self.texts() if text.home.name not in held]

    def _own(self, text):
        """The ids of the entries whose own English holds a text, each of its paragraphs as it is written."""
        parts = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
        return {entry.home.name for entry in self.texts()
                if parts and all(part in links.unbound(entry.source.read_text(encoding="utf-8")) for part in parts)}

    def own_names(self, text):
        """Every English name of the people whose own entry a text is: each one's title and other names. In
        such a text the entry's own forms hold, and a book takes these keys out of whatever table of names it
        gives a model beside them: a story may write "Süleyman" as "Prince Süleyman", and the entry does not."""
        own = self._own(text)
        return {name for row in self.rows() if row["kind"] == "person" and row["id"] in own
                for name in (row["title"], *row["also"]) if isinstance(name, str) and name}

    def names_in(self, text, lang):
        """The term of each entry whose English title stands in a text, as (title, term). A term that is the
        English title tells a model nothing, and is left out.

        A title is matched as it is written, as a name is: a title that is also a common word, `League`, is
        then not given for every `league` of a page. In a term's own text the word is the entry's thing in
        whatever letters, `A corvus was`, so there the entry's title is matched in small letters too.

        In a person's own text each other name of the person is given the term's `short`, where it has one:
        the form the language uses for the name alone. Each is an exact comparison of two strings."""
        forms, own, found = self.forms(lang) or {}, self._own(text), []
        for row in self.rows():
            title, id = row["title"], row["id"]
            name, _ = self.term(forms, id, lang)
            loose = re.IGNORECASE if id in own and row["kind"] == "term" else 0
            if name and isinstance(title, str) and name != title and \
                    re.search(rf"(?<!\w){re.escape(title)}(?!\w)", text, loose):
                found.append((title, name))
            short = forms[id].get("short") if name and isinstance(forms.get(id), dict) else None
            if row["kind"] == "person" and id in own and isinstance(short, str) and short.strip():
                found += [(other, short) for other in row["also"] if other not in (title, short)
                          and re.search(rf"(?<!\w){re.escape(other)}(?!\w)", text)]
        return sorted(dict.fromkeys(found), key=lambda pair: -len(pair[0]))

    # the strings --------------------------------------------------------------------------------------------------

    def catalogue(self, id, lang):
        return self.entries / id / "i18n" / f"{lang}.yaml"

    def images(self, ids):
        """The image folders of the book that the English texts of these entries show, each once: an `@image`
        name through the book's names of entry images, or the id of a folder itself. A name that waits for its
        image, or has `none`, shows nothing."""
        named, shared = names(self.story), self.root / "content" / "shared" / "images"
        found = []
        for id in ids:
            text = text_of(self.entries / id)
            for name in IMAGE.findall(text.read_text(encoding="utf-8")) if text.is_file() else []:
                folder = shared / named.get(name, name)
                if (folder / "image.yaml").is_file():
                    found.append(folder)
        return list(dict.fromkeys(found))

    def catalogues(self, lang):
        """The catalogue of each entry that is not held back, and of each image such an entry shows: a caption
        is a string of the entry that shows it, so it is written, reviewed and stamped with the entry."""
        worked = self.worked(lang)
        files = [self.catalogue(id, lang) for id in worked]
        files += [folder / "i18n" / f"{lang}.yaml" for folder in self.images(worked)]
        return [file for file in files if file.is_file()]

    def fingerprint(self, lang, stamps, parts=("texts", "strings")):
        """lisan's, and with the strings the English title and fixed line of each person: a `role` that was
        written again opens the review of its translation, also where the translator wrote the same words as
        before. A story with no people has the digest it always had."""
        value, people = super().fingerprint(lang, stamps, parts), set(self.person_ids())
        mine = [id for id in self.worked(lang) if id in people] if "strings" in parts else []
        if not mine:
            return value
        english = {id: load(self.entries / id / "entry.yaml") for id in mine}
        fixed = {id: {part: str(meta.get(part)) for part in ("title", *PERSON)}
                 for id, meta in english.items() if isinstance(meta, dict)}
        return hashlib.sha256(f"{value}\0{json.dumps(fixed, sort_keys=True, ensure_ascii=False)}".encode()).hexdigest()

    def captions_lacking(self, lang):
        """The catalogue of each image an entry of the run shows: written, with no empty value. An image a page
        of the story shows too has its catalogue already, and then lacks nothing here."""
        lacks = []
        for folder in self.images(self.worked(lang)):
            file = folder / "i18n" / f"{lang}.yaml"
            where = file.relative_to(self.root)
            if not file.is_file():
                lacks.append(f"{where} is not written: the caption of an image an entry shows")
                continue
            values, problem = read_yaml(file)
            if problem or not isinstance(values, dict):
                lacks.append(f"{where} cannot be read as a mapping")
                continue
            empty = [key for key, value in values.items() if value is None or not str(value).strip()]
            if empty:
                lacks.append(f"{where}: {len(empty)} keys have no value, the first is {empty[0]}")
        return lacks

    def strings_lacking(self, lang):
        """An entry's strings are its title and its sources. Its catalogue is written and holds the title, which
        is the term of the terms file, letter for letter: so a term that is put right after the title was
        written asks for the title again. A source is a book's or an archive's own name, and may stand as it
        is. A person's catalogue holds the fixed line too, each part the English entry has: `born`, `died` and
        `role`. None may stand untranslated, since "about 1470" and "unknown" are English words."""
        lacks, forms, people = [], self.forms(lang) or {}, set(self.person_ids())
        for id in self.worked(lang):
            file = self.catalogue(id, lang)
            where = file.relative_to(self.root)
            if not file.is_file():
                lacks.append(f"{where} is not written")
                continue
            values, problem = read_yaml(file)
            if problem or not isinstance(values, dict):
                lacks.append(f"{where} cannot be read as a mapping")
                continue
            # kitap reads a catalogue flat or nested
            nested = values.get("entry")
            title = values.get(TITLE) or (nested.get("title") if isinstance(nested, dict) else None)
            name, _ = self.term(forms, id, lang)
            if not (isinstance(title, str) and title.strip()):
                lacks.append(f"{where}: {TITLE} has no value")
            elif title != name:
                lacks.append(f"{where}: {TITLE} is \"{title}\", and the term of i18n/terms/{lang}.yaml is "
                             f"\"{name}\": write the term as the title, and in the entry's text")
            if id in people:
                english = load(self.entries / id / "entry.yaml")
                for part in PERSON if isinstance(english, dict) else ():
                    value = values.get(f"entry.{part}") or (nested.get(part) if isinstance(nested, dict) else None)
                    if english.get(part) and not (isinstance(value, str) and value.strip()):
                        lacks.append(f"{where}: entry.{part} has no value (English: {english[part]})")
        return lacks + self.captions_lacking(lang)

    # the person's own form of the name ----------------------------------------------------------------------------

    def native_lacking(self, lang):
        """Where a language writes what is not translated, a line each. The person's own form of the name is in
        `entry.yaml` alone, and kitap shows it beside the title in every language: so a translated text does
        not write it in parentheses, and a catalogue has no key for it. The exact letters are counted."""
        people, lacks = set(self.person_ids()), []
        for id in self.worked(lang):
            meta = load(self.entries / id / "entry.yaml") if id in people else None
            if not isinstance(meta, dict):
                continue
            target, file = self.entries / id / "text" / f"{lang}.md", self.catalogue(id, lang)
            twice = native.repeats(target.read_text(encoding="utf-8"), meta.get("native")) if target.is_file() else 0
            if twice:
                lacks.append(f"{target.relative_to(self.root)}: it writes `({meta['native']['text']})` {twice} "
                             "times: the book shows that form beside the title, so the text leaves it out")
            values = load(file) if file.is_file() else None
            nested = values.get("entry") if isinstance(values, dict) else None
            if isinstance(values, dict) and ("entry.native" in values or
                                             (isinstance(nested, dict) and "native" in nested)):
                lacks.append(f"{file.relative_to(self.root)}: no key entry.native: the person's own form of the "
                             "name is not translated, and stands in entry.yaml alone")
        return lacks

    # the bindings -------------------------------------------------------------------------------------------------

    @property
    def unbound_file(self):
        return self.story / ".plan" / "glossary" / "unbound.yaml"

    def unbound(self, lang):
        """{entry id: why} of the terms an agent left unbound in the language on purpose: the translated
        sentence has no word for the thing. The agent writes it down, so the choice is a file a reviewer reads
        and git holds, and no check asks for that binding again."""
        data = load(self.unbound_file)
        found = data.get(lang) if isinstance(data, dict) else None
        if not isinstance(found, dict):
            return {}
        # a line with no reason is no decision that a reviewer can read
        return {str(id): why.strip() for id, why in found.items() if isinstance(why, str) and why.strip()}

    def bound_pages(self, lang):
        """(entry id, the translated text of the page that binds it) of each entry that is not held back, a
        term or a person."""
        folders, worked = pages(self.story), set(self.worked(lang))
        return [(row["id"], folders[row["page"]] / "text" / f"{lang}.md")
                for row in self.rows() if row["id"] in worked and row["page"] in folders]

    def pages_lacking(self, lang):
        """The pages that take a binding and have no text in the language yet, each once."""
        files = dict.fromkeys(file for _, file in self.bound_pages(lang) if not file.is_file())
        return [str(file.relative_to(self.root)) for file in files]

    def bound(self, lang):
        """{entry id: the words bound to it} in the translated text of the entry's page."""
        found = {}
        for id, file in self.bound_pages(lang):
            text = file.read_text(encoding="utf-8") if file.is_file() else ""
            found[id] = [word for word, to in BINDING.findall(text) if to == id]
        return found

    def bindings_lacking(self, lang):
        """The terms whose page binds no word to them in the language and that nobody left unbound, a line each.
        Only the mark of a binding is read, `](#id)`: which word carries it is the agent's choice."""
        left, bound = self.unbound(lang), self.bound(lang)
        return [f"{file.relative_to(self.root)} binds no word to #{id}" for id, file in self.bound_pages(lang)
                if file.is_file() and not bound[id] and id not in left]

    def bindings_digest(self, lang):
        """A digest of every binding in the translated texts of the story's pages and of its entries, and of the
        terms left unbound. A stamp reads a text without its bindings, so this is the one place where a change
        of a binding asks for a review. Every text is read, not the page of each term alone: a binding written
        into any other page is one kitap's check refuses."""
        bound = {}
        for text in (*self.pages.texts(), *self.texts()):
            target = text.target(lang)
            found = BINDING.findall(target.read_text(encoding="utf-8")) if target.is_file() else []
            if found:
                bound[str(target.relative_to(self.root))] = found
        parts = {"bound": bound, "unbound": self.unbound(lang)}
        return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

    def extra_fingerprint(self, lang):
        """The bindings, for the work an answer of kitap is kept for: kitap's check reads them and no stamp
        does. Nothing where the story has no list of its glossary, so such a story's key is that of its pages."""
        return self.bindings_digest(lang) if self.covers_bindings else ""

    # kitap's check ------------------------------------------------------------------------------------------------

    def _in_entry(self, where, ids):
        file = self.root / where
        return any(file.is_relative_to(self.entries / id) for id in ids)

    def _in_image(self, where, ids):
        """True for a file of an image folder that one of these entries shows."""
        file = self.root / where
        return any(file.is_relative_to(folder) for folder in self.images(ids))

    def owns(self, lang, problem):
        """An entry's text and catalogue, and a page whose glossary ids differ from its English. Nothing where
        the story has no list of its glossary: the glossary's reviewer is then no task of the run, and a problem
        this unit owned would be asked of nobody."""
        if not self.covers_bindings:
            return False
        if problem["kind"] == BINDINGS:
            return True
        return self._in_entry(problem["where"], self.ids()) or self._in_image(problem["where"], self.ids())

    def accepts(self, lang, problem):
        """What follows from an entry that is held back, or from a term left unbound on purpose: the held entry
        has no title in the language, and its page, or the page of the term left unbound, lacks that one
        glossary id. Read from the files, never from kitap's sentence."""
        held = {text.home.name for text in self.held(lang)}
        if problem["kind"] == CATALOGUE:
            # The caption of an image that held entries alone show waits with them. One that an entry of the
            # run shows too is asked for.
            worked = self.worked(lang)
            return self._in_entry(problem["where"], held) or (
                self._in_image(problem["where"], held) and not self._in_image(problem["where"], worked))
        if problem["kind"] != BINDINGS:
            return False
        page = self.story / problem["where"]
        english, text = text_of(page), page / "text" / f"{lang}.md"
        if not english.is_file() or not text.is_file():
            return False
        wanted = {id for _, id in BINDING.findall(english.read_text(encoding="utf-8"))}
        found = {id for _, id in BINDING.findall(text.read_text(encoding="utf-8"))}
        return found <= wanted and wanted - found <= held | set(self.unbound(lang))


# The tasks -----------------------------------------------------------------------------------------------------------

class EntriesTask:
    """What every task of a glossary's translation has. Declared before lisan's task."""

    own_kinds = (GlossaryEntries,)

    def entries(self):
        return next(unit for unit in self.units() if isinstance(unit, GlossaryEntries))

    def is_eligible(self):
        """No task of a run while the story has no list of its glossary, of terms or of people. A story
        translated first and given a glossary later, or people later, is run again: its pages are settled,
        these tasks work, and the stamp is written again."""
        try:
            return super().is_eligible() and self.entries().covers_bindings
        except LookupError:
            return False

    def settled(self):
        """True where nothing of the language is left for the run, its pages and its entries. An entry that
        another story's run translated and stamped is settled for this story too, and its word is still to be
        bound in this story's page: so the work on a glossary is done when the run is, not when its entries
        are.

        Also true where every entry is held back: then no text, no title and no binding is asked for, and a
        reviewer started for the glossary would be paid to read nothing."""
        return constraints.settled(self.run_units(), self.lang) or self.entries().at_rest(self.lang)

    def block_until_written(self):
        waits = self.entries().unwritten()
        self.block_if(waits, f"{len(waits)} entries of the story's glossary have no English text yet: the "
                             "glossary is made first")

    def block_until_terms(self):
        # Every entry of the run has its key in the terms file before one is written: a model is given each
        # entry's term, and "held back" is read from the statuses once every term was looked for.
        waits = self.entries().terms_lacking(self.lang)
        self.block_if(waits, f"{len(waits)} entries have no term in i18n/terms/{self.lang}.yaml yet")

    def block_until_pages(self):
        # The page that takes a binding has its translation.
        waits = self.entries().pages_lacking(self.lang)
        self.block_if(waits, f"{len(waits)} pages that bind a word have no text in {self.lang} yet")

    def guides(self, name, shared=None):
        """What a signal names for its agent to read, and the files of the glossary it works on. `guide` is
        kitap's steps of the role, `instructions` and `rules` are this package's, and the book's own come first
        where they differ."""
        unit = self.entries()
        own = getattr(self, "instructions", None)
        held = list(unit.held(self.lang).values())
        # Each rule file and each list where the story has it: a story may have terms, people, or both. The
        # two rule files differ on purpose: a term's entry tells no story, and a person's tells a life.
        terms, people = unit.terms.file.is_file(), unit.names.file.is_file()
        return {"guide": f"{GUIDES}/{name}",
                "instructions": shown(AGENTS / "glossary-translation.md", self.root),
                **({"rules": shown(AGENTS / "glossary.md", self.root)} if terms or not people else {}),
                **({"people_rules": shown(AGENTS / "people.md", self.root)} if people else {}),
                **({"model_drafts": shown(LISAN_AGENTS / shared, self.root)} if shared else {}),
                **({"book_rules": BOOK_RULES} if (self.root / BOOK_RULES).is_file() else {}),
                **({"book_writing_rules": f"agents/{name}"} if (self.root / "agents" / name).is_file() else {}),
                **({"book_instructions": own} if own else {}),
                **({"list": shown(unit.terms.file, self.root)} if terms or not people else {}),
                **({"people": shown(unit.people.file, self.root), "people_names": shown(unit.names.file, self.root)}
                   if people else {}),
                "entries": shown(unit.entries, self.root),
                "terms": shown(unit.terms_file(self.lang), self.root),
                "unbound": shown(unit.unbound_file, self.root),
                **({"held_back": first(held)} if held else {})}

    def lacking(self, texts=False):
        """What the agent's work on the entries still lacks, a line each."""
        unit = self.entries()
        lacks = [f"{shown(text.target(self.lang), self.root)} is not written"
                 for text in (unit.missing(self.lang) if texts else [])]
        return (lacks + unit.strings_lacking(self.lang) + unit.native_lacking(self.lang)
                + unit.bindings_lacking(self.lang))

    def bindings_fingerprint(self):
        return self.entries().bindings_digest(self.lang)


class FindEntryTermsTask(EntriesTask, Producer, tasks.FindNameFormsTask):
    """An agent finds the term the language uses for each entry of the run, in sources written in the language,
    and writes it into `i18n/terms/<lang>.yaml` by the entry's id. It comes before any entry is drafted or
    translated, with either source of the texts: a term is a search in sources, never a model's work. A term
    it cannot find gets its key with `status: unsourced`. That is an answer: the entry is held back and the
    site shows it in English. A key that another story's run wrote stands and is not looked up again.

    With a model as the source it is not paid for on a day the draft cannot follow. The entries it frees are
    what the unit says it waits for (GlossaryEntries.awaited), so lisan's own gates hold it, as they hold a
    name finder: until the day's figure is read, until the languages named before its own are drafted whole,
    while the day has no room for every entry it frees, and after a stop (StartsToday and RunGoesOn, which it
    has from its base). The entries are drafted after the pages of the language, so it waits for those too. It
    is no fallback: it writes a terms file, and never a text a model was meant to write."""

    class Meta:
        abstract = True

    groups = "glossary-name-finder"
    agent_name = "glossary-name-finder-{lang}"

    def settled(self):
        """True where the run is. Not where every entry is held back, as for the glossary's other tasks: a
        term that is written wrong holds its entry back, and is still this task's to put right."""
        return constraints.settled(self.run_units(), self.lang)

    def block_until_the_pages_are_drafted(self):
        # The entries' draft runs after the pages' draft of the language. While a page is left for the model,
        # the day's room is the pages', and whether the entries will fit after them is not known.
        if not self.cf or not self.entries().awaited(self.lang):
            return
        others = [other for other in self.run_units() if not isinstance(other, GlossaryEntries)]
        pages = constraints.left(others, self.lang, self.blocks)
        self.block_if(pages, f"{len(pages)} texts of the pages of {self.lang} are drafted first")

    @gate
    def can_check(self):
        if not self.settled():
            self.block_until_written()
            self.block_until_the_pages_are_drafted()
        return True

    def review_fingerprint(self):
        return self.entries().terms_digest(self.lang)

    def agent_context(self):
        context = self.guides("translator.md")
        # kitap's guide of a translator and the notes of a glossary's translation are not this agent's work
        for name in ("guide", "instructions", "rules", "unbound", "held_back"):
            context.pop(name, None)
        return {"task": "find-entry-terms", "language": self.lang,
                "terms_instructions": shown(AGENTS / "glossary-terms.md", self.root), **context}

    def lacking(self, texts=False):
        unit = self.entries()
        where = f"i18n/terms/{self.lang}.yaml"
        faults = unit.term_faults(self.lang)
        if unit.terms_problem(self.lang):
            # The one line: a file that cannot be read shows no key, and "no key" would ask the agent to look
            # up terms that stand in the file it has to mend.
            return faults
        return [f"{id}: no key in {where}" for id in unit.terms_lacking(self.lang)] + faults

    @gate
    def check(self):
        lacks = [] if self.settled() else self.lacking()
        if lacks:
            self.require_action(f"the terms of {self.lang} lack {len(lacks)} things", context={"lacks": first(lacks)})
        return True


class TranslateEntriesCloudflareTask(EntriesTask, tasks.TranslatePagesCloudflareTask):
    """A model writes the text of each entry the language lacks, under the day's budget. It writes no title and
    binds no word."""

    class Meta:
        abstract = True

    @gate
    def can_check(self):
        self.block_until_written()
        self.block_until_terms()
        return super().can_check()


class TranslateEntriesClaudeTask(EntriesTask, tasks.TranslatePagesStringsClaudeTask):
    """An agent translates the glossary into the language: each entry's text, title and sources, and the word
    of each term bound in the translated text of its page."""

    class Meta:
        abstract = True

    groups = "glossary-translator"
    agent_name = "glossary-translator-{lang}"

    @gate
    def can_check(self):
        if not self.settled():
            self.block_until_written()
            self.block_until_terms()
            self.block_until_pages()
        return super().can_check()

    def review_fingerprint(self):
        return f"{fingerprint(self.units(), self.lang, self.blocks)}\n{self.bindings_fingerprint()}"

    def agent_context(self):
        return {"task": "translate-entries-claude", "language": self.lang, **self.guides("translator.md")}

    @gate
    def check(self):
        lacks = [] if self.settled() else self.lacking(texts=True)
        if lacks:
            self.require_action(f"the glossary's translation into {self.lang} lacks {len(lacks)} things",
                                context={"lacks": first(lacks)})
        return True


class FinishEntriesClaudeTask(EntriesTask, tasks.TranslateStringsClaudeTask):
    """An agent finishes the entries whose texts a model wrote: each entry's title and sources, and the word of
    each term bound in the translated text of its page. Cloudflare translates text and nothing else: a title is
    a term looked up in sources, and a binding is the choice of a word."""

    class Meta:
        abstract = True

    groups = "glossary-translator"
    agent_name = "glossary-translator-{lang}"

    @gate
    def can_check(self):
        if not self.settled():
            self.block_until_written()
            self.block_until_terms()
            self.block_until_drafted()
            self.block_if(not self.listed(), f"{self.lang} is not listed yet")
            self.block_until_pages()
        return True

    def review_fingerprint(self):
        return f"{fingerprint(self.units(), self.lang, self.blocks, ('strings',))}\n{self.bindings_fingerprint()}"

    def agent_context(self):
        return {"task": "finish-entries-claude", "language": self.lang, **self.guides("translator.md")}

    @gate
    def check(self):
        lacks = [] if self.settled() else self.lacking()
        if lacks:
            self.require_action(f"the entries of {self.lang} lack {len(lacks)} things",
                                context={"lacks": first(lacks)})
        return True


class ReviewEntriesTranslationTask(EntriesTask, tasks.ReviewTranslationTask):
    """The glossary's translation is reviewed against the English by an agent, with either source, and fixed in
    place: each entry, its title against the book's terms, and each bound word in its sentence."""

    class Meta:
        abstract = True

    groups = "glossary-translation-reviewer"
    agent_name = "glossary-translation-reviewer-{lang}"

    def agent_context(self):
        return {**super().agent_context(), "task": "review-entries-translation"}

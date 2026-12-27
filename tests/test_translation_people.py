"""The people of a glossary in the translation of a story: the unit reads people and terms alike, a person's name
in the language is found by the finder of entry terms, and a story that was translated and stamped before it had
people takes them up in one more run, with its settled pages not written again."""

import yaml

from book import DONE, FORMS, UNSOURCED, Book
from sozluk import glossary, retire
from sozluk.cleantext import clean
from sozluk.people import People, PeopleNames

PAGES = {"010-court": "Selim rules the state. Bayezid waits in the east.\n",
         "020-war": "Selim marches against Bayezid.\n"}
PICKS = [{"name": "Selim", "who": "Ottoman sultan", "why": "his war", "page": "court", "word": "Selim",
          "earlier": [], "later": {"page": "war", "word": "Selim"}}]
TEXT = ("Selim I doubled the state in eight years.\n\n@image selim-i-portrait\n\nSelim the Grim he was called.\n\n"
        "Selim was born in Amasya.\n")
SELIM = {"name": "Yavuz Sultan Selim", "short": "Selim", "status": "sourced",
         "sources": [{"file": "sources/a.txt", "quote": "Yavuz Sultan Selim tahta çıktı. Selim doğuya yürüdü."},
                     {"file": "sources/b.txt", "quote": "Yavuz Sultan Selim 1520'de öldü."}]}


def book_of(tmp_path, monkeypatch, **more):
    """A story with no list of terms and no people yet, as `genpei-war` is."""
    book = Book(tmp_path, monkeypatch, glossary=False, forms=None, pages=PAGES, **more)
    for id in ("corvus", "quinquereme"):
        for file in sorted((book.entries / id).rglob("*"), reverse=True):
            file.unlink() if file.is_file() else file.rmdir()
        (book.entries / id).rmdir()
    (book.root / ".fake").mkdir(exist_ok=True)
    (book.root / ".fake" / "people").write_text("")
    book.found = {"selim-i": SELIM}
    book.words = {"selim-i": "Selim"}
    return book


def add_people(book, image=True):
    """What the workflow `glossary` leaves for the story's one person: the list, the names, the entry with its
    placed portrait, and the name bound in the English text."""
    plan = book.folder / ".plan" / "glossary"
    plan.mkdir(parents=True, exist_ok=True)
    People(book.folder).file.write_text(yaml.safe_dump(PICKS))
    (book.folder / ".names-people").mkdir(exist_ok=True)
    (book.folder / ".names-people" / "a.txt").write_text("Selim I was sultan.\nSelim I (سليم) was sultan.\n")
    PeopleNames(book.folder).file.write_text(yaml.safe_dump([{
        "name": "Selim", "id": "selim-i", "title": "Selim I", "also": ["Selim", "Selim the Grim"], "wikidata": "Q1",
        "entry": "new", "not_same": [],
        "native": {"text": "سليم", "lang": "ota", "file": f"content/{book.story}/.names-people/a.txt",
                   "quote": "Selim I (سليم) was sultan."},
        "sources": [{"file": f"content/{book.story}/.names-people/a.txt", "quote": "Selim I was sultan."}]}]))
    folder = book.entries / "selim-i"
    (folder / "text").mkdir(parents=True)
    (folder / "entry.yaml").write_text(yaml.safe_dump({
        "kind": "person", "title": "Selim I", "also": ["Selim", "Selim the Grim"], "wikidata": "Q1",
        "born": "about 1470", "died": "1520", "role": "Ottoman sultan", "sources": ["A history."],
        "native": {"text": "سليم", "lang": "ota"}}, allow_unicode=True))
    (folder / "text" / "en.md").write_text(TEXT)
    picture = book.root / "content" / "shared" / "images" / "selim-portrait-1a2b3c"
    picture.mkdir(parents=True)
    (picture / "image.yaml").write_text("caption: Selim, painted a century later.\nfile: a.jpg\n")
    glossary.names_file(book.folder).write_text(
        f'"selim-i-portrait": "{"selim-portrait-1a2b3c" if image else "none"}"\n')
    court = book.folder / "pages" / "010-court" / "text" / "en.md"
    court.write_text(court.read_text().replace("Selim", "[Selim](#selim-i)", 1))
    assert PeopleNames(book.folder).lacks() == [] and People(book.folder).lacks() == []


def stamped(book, *languages):
    """The story translated and stamped in these languages, before it has any people."""
    for lang in languages:
        final = book.rounds("claude", lang).go()
        assert set(final.values()) <= DONE
        assert set(book.stamps(book.folder, lang)) == {"court", "war"}


def files(book, lang):
    return {str(file.relative_to(book.root)): file.read_bytes() for file in book.root.rglob("*")
            if file.is_file() and (file.name in (f"{lang}.md", f"{lang}.yaml"))}


def test_a_story_with_people_and_no_terms_is_taken_and_one_with_neither_is_not(tmp_path, monkeypatch):
    book = book_of(tmp_path, monkeypatch)
    unit = book.glossary()
    assert not unit.covers_bindings and unit.texts() == []
    add_people(book)
    unit = book.glossary()
    assert unit.covers_bindings and unit.ids() == unit.person_ids() == ["selim-i"]
    assert [text.home.name for text in unit.texts()] == ["selim-i"] and unit.unready() is None
    # the finder is asked for the person's key, as for a term's
    assert unit.terms_lacking("tr") == ["selim-i"]


def test_people_and_terms_are_read_alike(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    book.folder.joinpath("pages", "020-land", "text", "en.md").write_text("Selim marched. Selim again.\n")
    People(book.folder).file.write_text(yaml.safe_dump([{**PICKS[0], "page": "land", "later": None}]))
    PeopleNames(book.folder).file.write_text(yaml.safe_dump([{"name": "Selim", "id": "selim-i", "title": "Selim I",
                                                             "also": ["Selim"]}]))
    unit = book.glossary()
    assert unit.ids() == ["corvus", "quinquereme", "selim-i"] and unit.person_ids() == ["selim-i"]
    assert "1 entries of the story's glossary have no English text yet, the first is selim-i" in unit.unready()
    PeopleNames(book.folder).file.unlink()
    assert "come together" in book.glossary().unready()


def test_a_persons_strings_short_form_and_caption_are_counted(tmp_path, monkeypatch):
    book = book_of(tmp_path, monkeypatch)
    add_people(book)
    (book.root / "sources").mkdir(exist_ok=True)
    (book.root / "sources" / "a.txt").write_text("Yavuz Sultan Selim tahta çıktı. Selim doğuya yürüdü.\n")
    (book.root / "sources" / "b.txt").write_text("Yavuz Sultan Selim 1520'de öldü.\n")
    book.forms("tr", {"selim-i": {**SELIM, "short": "Selim Han"}})
    unit = book.glossary()
    assert any('its short form "Selim Han" is in none of its quotes' in line for line in unit.term_faults("tr"))
    book.forms("tr", {"selim-i": SELIM})
    assert not any("short" in line for line in unit.term_faults("tr"))
    # in the person's own text the title takes the term and each other name the short form
    assert unit.names_in(TEXT, "tr") == [("Selim the Grim", "Selim"), ("Selim I", "Yavuz Sultan Selim")]
    assert unit.names_in("Selim the Grim marched.", "tr") == [], "a page keeps the form of its own names"
    # the strings: the title, the three of the fixed line, and the caption of the image the entry shows
    lacks = unit.strings_lacking("tr")
    assert "content/shared/glossary/selim-i/i18n/tr.yaml is not written" in " ".join(lacks)
    assert any("content/shared/images/selim-portrait-1a2b3c/i18n/tr.yaml is not written" in line for line in lacks)
    unit.catalogue("selim-i", "tr").parent.mkdir(parents=True)
    unit.catalogue("selim-i", "tr").write_text('entry.title: "Yavuz Sultan Selim"\nentry.born: "1470 dolayları"\n')
    lacks = unit.strings_lacking("tr")
    assert any("entry.died has no value (English: 1520)" in line for line in lacks)
    assert any("entry.role has no value" in line for line in lacks) and not any("entry.born" in l for l in lacks)
    unit.catalogue("selim-i", "tr").write_text('entry.title: "Selim"\nentry.born: "a"\nentry.died: "b"\n'
                                               'entry.role: "c"\n')
    assert any("Yavuz Sultan Selim" in line for line in unit.strings_lacking("tr")), "the title is the term"
    target, where = book.entry("selim-i"), "content/shared/glossary/selim-i/text/tr.md"
    # the person's own form of the name: no string of the entry, in no catalogue, and in no text in parentheses
    assert unit.native_lacking("tr") == [] and not any("native" in line for line in unit.strings_lacking("tr"))
    target.write_text(TEXT.replace("Selim I doubled", "Selim I (سليم) doubled"))
    unit.catalogue("selim-i", "tr").write_text('entry.title: "Yavuz Sultan Selim"\nentry.native: "سليم"\n')
    assert unit.native_lacking("tr") == [
        f"{where}: it writes `(سليم)` 1 times: the book shows that form beside the title, so the text leaves it out",
        "content/shared/glossary/selim-i/i18n/tr.yaml: no key entry.native: the person's own form of the name is "
        "not translated, and stands in entry.yaml alone"]


def test_an_unsourced_term_names_what_was_tried(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch, forms={"corvus": FORMS["corvus"], "quinquereme": {"status": "unsourced"}})
    assert book.glossary().term_faults("tr") == [
        "quinquereme: status unsourced takes what was tried, under `tried`: at least 2 searches, each a line, "
        "since the entry is then shown in English"]
    book.forms("tr", {"corvus": FORMS["corvus"], "quinquereme": UNSOURCED})
    assert book.glossary().term_faults("tr") == []


def test_a_stamped_story_takes_up_its_people_and_its_settled_pages_are_not_written_again(tmp_path, monkeypatch):
    """`genpei-war`: translated and stamped in two languages, then given people. The run of one language makes
    the person's term, entry, binding, review and stamp. The pages' translator and reviewer are not started, no
    word of a settled page changes, and the other language is not touched."""
    book = book_of(tmp_path, monkeypatch)
    stamped(book, "tr", "ja")
    pages = {id: book.page(id, "tr").read_text() for id in ("court", "war")}
    page_stamps, japanese = book.stamps(book.folder), files(book, "ja")
    add_people(book)
    # binding a person in the English breaks neither language: kitap shows the entry in English until it is
    # translated, and a stamp reads a text without its bindings
    assert book.units()[0].settled("tr") and book.units()[0].settled("ja")

    rounds = book.rounds("claude", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert rounds.started == ["glossary-name-finder-tr", "glossary-translator-tr", "glossary-translation-reviewer-tr"]
    assert yaml.safe_load((book.root / "i18n" / "terms" / "tr.yaml").read_text())["selim-i"]["name"] == \
        "Yavuz Sultan Selim"
    # the entry: its text, its strings, its caption, its stamp
    assert book.entry("selim-i").is_file()
    strings = yaml.safe_load(book.glossary().catalogue("selim-i", "tr").read_text())
    assert strings["entry.title"] == "Yavuz Sultan Selim" and strings["entry.role"]
    assert (book.root / "content/shared/images/selim-portrait-1a2b3c/i18n/tr.yaml").is_file()
    assert set(book.stamps(book.entries / "selim-i")) == {"text"}
    # the pages: one link more in the page that binds the person, and not one other character
    court = book.page("court", "tr").read_text()
    assert "[Selim](#selim-i)" in court and clean(court) == clean(pages["court"]) == pages["court"]
    assert book.page("war", "tr").read_text() == pages["war"]
    assert book.stamps(book.folder) == page_stamps
    assert files(book, "ja") == japanese, "the other language is as it was"

    again = book.rounds("claude", "tr")
    assert set(again.go().values()) <= DONE and again.started == []


def rewritten(book, change):
    """What the glossary's workflow does around a rewrite: the English is noted when the writer is asked, the
    writer changes it, and the translations of what changed are taken away."""
    retire.note(book.folder, "a-session", ["selim-i"])
    change(book.entries / "selim-i")
    return retire.retire(book.folder, "a-session", ["selim-i"])


def test_an_entry_that_was_written_again_is_translated_again_and_nothing_else_is(tmp_path, monkeypatch):
    """The English text of a stamped entry was written again. As it stands the language is settled, and a run
    starts nobody: lisan reads no hash to say what is left, so the old translation would stay for good. Once it
    is taken away, as the glossary's workflow does, one run writes the entry again, has it reviewed and stamps
    it. No page is written again, the terms finder is not started, and the other language is as it was."""
    book = book_of(tmp_path, monkeypatch)
    stamped(book, "tr", "ja")
    add_people(book)
    home = book.entries / "selim-i"
    # the entry in its earlier shape: the mark of the life, in the English and so in its translation
    (home / "text" / "en.md").write_text(TEXT.replace("Selim was born", "<!-- life -->\n\nSelim was born"))
    assert set(book.rounds("claude", "tr").go().values()) <= DONE
    pages = {id: book.page(id, "tr").read_text() for id in ("court", "war")}
    page_stamps, japanese, first = book.stamps(book.folder), files(book, "ja"), book.stamps(home)
    catalogue, old = book.glossary().catalogue("selim-i", "tr").read_text(), book.entry("selim-i").read_text()
    assert "<!-- life -->" in old

    said = rewritten(book, lambda home: (home / "text" / "en.md").write_text(TEXT.replace("doubled", "tripled")))
    assert len(said) == 1 and said[0].startswith("retired in tr: content/shared/glossary/selim-i/text/tr.md: ")
    assert "A run of the translation into tr is owed" in said[0]
    assert not book.entry("selim-i").exists() and "text" not in book.stamps(home)
    copy = next((book.root / ".cache" / "sozluk" / "retired").iterdir())
    assert (copy / "content/shared/glossary/selim-i/text/tr.md").read_text() == old
    assert (copy / "retired.txt").read_text().splitlines() == said

    rounds = book.rounds("claude", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert rounds.started == ["glossary-translator-tr", "glossary-translation-reviewer-tr"]
    assert "tripled" in book.entry("selim-i").read_text() and "<!--" not in book.entry("selim-i").read_text()
    assert book.stamps(home)["text"] != first["text"]
    assert book.glossary().catalogue("selim-i", "tr").read_text() == catalogue
    assert {id: book.page(id, "tr").read_text() for id in ("court", "war")} == pages
    assert book.stamps(book.folder) == page_stamps and files(book, "ja") == japanese
    again = book.rounds("claude", "tr")
    assert set(again.go().values()) <= DONE and again.started == []


def test_a_role_that_was_written_again_is_translated_and_reviewed_before_the_next_stamp(tmp_path, monkeypatch):
    """The writer changed `role` and no word of the text. The key goes from the catalogue with its stamp, the
    text stays, and the language is not settled: the translator writes the key, the reviewer is started, and
    only then is the entry stamped again."""
    book = book_of(tmp_path, monkeypatch)
    stamped(book, "tr")
    add_people(book)
    assert set(book.rounds("claude", "tr").go().values()) <= DONE
    home, text = book.entries / "selim-i", book.entry("selim-i").read_text()

    def change(home):
        meta = yaml.safe_load((home / "entry.yaml").read_text())
        (home / "entry.yaml").write_text(yaml.safe_dump({**meta, "role": "Ottoman sultan from 1512"},
                                                        allow_unicode=True))
    said = rewritten(book, change)
    assert len(said) == 1 and "i18n/tr.yaml, the key entry.role" in said[0]
    strings = yaml.safe_load(book.glossary().catalogue("selim-i", "tr").read_text())
    assert "entry.role" not in strings and strings["entry.title"] and book.entry("selim-i").read_text() == text
    assert book.glossary().keys_taken("tr") == ["selim-i"] and not book.glossary().settled("tr")
    # a catalogue with every key taken away holds its comment alone: it still lacks its keys
    catalogue, held = book.glossary().catalogue("selim-i", "tr"), book.glossary().catalogue("selim-i", "tr").read_text()
    catalogue.write_text("# the strings of Selim\n")
    assert book.glossary().keys_taken("tr") == ["selim-i"] and not book.glossary().settled("tr")
    catalogue.write_text(held)

    rounds = book.rounds("claude", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert rounds.started == ["glossary-translator-tr", "glossary-translation-reviewer-tr"]
    assert yaml.safe_load(book.glossary().catalogue("selim-i", "tr").read_text())["entry.role"]
    assert book.entry("selim-i").read_text() == text and book.glossary().settled("tr")


def test_a_person_whose_name_is_not_found_is_shown_in_english_and_holds_nothing_back(tmp_path, monkeypatch):
    book = book_of(tmp_path, monkeypatch)
    stamped(book, "tr")
    add_people(book)
    book.found = {}
    rounds = book.rounds("claude", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert not book.entry("selim-i").exists() and "](#" not in book.page("court", "tr").read_text()
    # the caption of an image that a held entry alone shows waits with the entry
    assert book.glossary().captions_lacking("tr") == []


def test_a_caption_waits_only_where_held_entries_alone_show_the_image(tmp_path, monkeypatch):
    """Two people show one picture. While both are held back its caption waits with them. Once one of them is
    worked on, the caption is asked for, and kitap's line about it is nobody's excuse."""
    book = book_of(tmp_path, monkeypatch)
    add_people(book)
    # a second person of the story, whose text shows the same picture
    People(book.folder).file.write_text(yaml.safe_dump([*PICKS, {**PICKS[0], "name": "Bayezid", "word": "Bayezid"}]))
    names = yaml.safe_load(PeopleNames(book.folder).file.read_text())
    PeopleNames(book.folder).file.write_text(yaml.safe_dump([*names, {
        **names[0], "name": "Bayezid", "id": "bayezid", "title": "Bayezid", "also": [], "wikidata": "Q2"}]))
    (book.entries / "bayezid" / "text").mkdir(parents=True)
    (book.entries / "bayezid" / "entry.yaml").write_text("kind: person\ntitle: Bayezid\n")
    (book.entries / "bayezid" / "text" / "en.md").write_text("Bayezid lost.\n\n@image selim-portrait-1a2b3c\n")
    unit = book.glossary()
    caption = {"kind": "catalogue", "where": "content/shared/images/selim-portrait-1a2b3c/i18n/tr.yaml",
               "line": "1 empty, caption"}
    assert unit.owns("tr", caption)
    book.forms("tr", {"selim-i": UNSOURCED, "bayezid": UNSOURCED})
    assert unit.worked("tr") == [] and unit.accepts("tr", caption) and unit.captions_lacking("tr") == []
    book.forms("tr", {"selim-i": SELIM, "bayezid": UNSOURCED})
    assert unit.worked("tr") == ["selim-i"]
    assert not unit.accepts("tr", caption), "an entry of the run shows it too"
    assert len(unit.captions_lacking("tr")) == 1
    # the catalogue of an entry that is worked on is never excused, and one of a held entry is
    assert not unit.accepts("tr", {**caption, "where": "content/shared/glossary/selim-i/i18n/tr.yaml"})
    assert unit.accepts("tr", {**caption, "where": "content/shared/glossary/bayezid/i18n/tr.yaml"})


def test_a_person_with_no_image_is_translated_and_stamped(tmp_path, monkeypatch):
    """An entry whose text has no `@image` line: the run of a language asks for no caption and ends stamped."""
    book = book_of(tmp_path, monkeypatch)
    stamped(book, "tr")
    add_people(book, image=False)
    text = book.entries / "selim-i" / "text" / "en.md"
    text.write_text(TEXT.replace("@image selim-i-portrait\n\n", ""))
    rounds = book.rounds("claude", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert "@image" not in book.entry("selim-i").read_text() and set(book.stamps(book.entries / "selim-i")) == {"text"}
    assert not (book.root / "content/shared/images/selim-portrait-1a2b3c/i18n/tr.yaml").exists()

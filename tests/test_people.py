"""The people of a story as they are read from the disk (sozluk.people): each count of the list, of the names, of
the entries and of the images, with the line its agent is given. And the three faults of the terms' checks that a
person's binding would set off."""

import pytest
import yaml

from people import PICKS, TEXT, Book
from sozluk import glossary, native, people
from sozluk.disk import digest
from sozluk.glossary import Entries, EntryImages, Terms
from sozluk.people import People, PersonImages, text_lacks


@pytest.fixture
def book(tmp_path, monkeypatch):
    return Book(tmp_path, monkeypatch)


def picked(book, *picks):
    People(book.folder).file.write_text(yaml.safe_dump(list(picks), allow_unicode=True))
    return People(book.folder).lacks()


def named(book, *lines):
    book.names().file.write_text(yaml.safe_dump(list(lines), allow_unicode=True))
    return book.names().lacks()


def says(lacks, words):
    return any(words in line for line in lacks)


def settled(book):
    """The list and the names of the two people, whole."""
    assert picked(book, *PICKS) == []
    assert named(book, book.name_line("Selim"), book.name_line("Bayezid")) == []


# The list (6.2) ----------------------------------------------------------------------------------------------------

def test_a_whole_list_lacks_nothing_and_an_empty_one_is_whole(book):
    assert picked(book, *PICKS) == []
    assert picked(book) == [] and People(book.folder).nobody()
    People(book.folder).file.unlink()
    assert People(book.folder).lacks() == [".plan/glossary/people.yaml is not written"]


@pytest.mark.parametrize("change, line", [
    ({"why": ""}, "its `why`"),
    ({"page": "zama"}, "a page of the story, not `zama`"),
    ({"word": "Sultan"}, "a word the text of `court` writes outside every link, not `Sultan`"),
    ({"word": "Lipara"}, "outside every link"),
    ({"earlier": None}, "its `earlier` as a list"),
    ({"later": None}, "nobody who appears on one page only is listed"),
    ({"later": {"page": "court", "word": "Selim"}}, "a page of the story that comes after `court`"),
    ({"later": {"page": "end", "word": "Murad"}}, "a word the text of `end` writes, not `Murad`"),
])
def test_the_list_says_what_a_person_lacks(book, change, line):
    assert says(picked(book, {**PICKS[0], **change}), line)


def test_a_story_has_five_people_at_most_and_a_name_once(book):
    assert says(picked(book, *([PICKS[0]] * 6)), "5 people at most in a story, not 6")
    assert says(picked(book, PICKS[0], PICKS[0]), "one entry in the list")


def test_a_page_binds_two_people_and_the_third_goes_to_the_next_page_that_names_them(book):
    """Ruling 12, by counting alone: a list that keeps the third on the page fails the count of the page, and one
    that moves them answers for the page they left."""
    book.page("court").write_text("Selim rules. Bayezid waits. Ahmed plots.\n")
    book.page("war").write_text("Selim marches against Bayezid and Ahmed.\n")
    ahmed = {**PICKS[0], "name": "Ahmed", "word": "Ahmed", "later": {"page": "war", "word": "Ahmed"}}
    lacks = picked(book, *PICKS, ahmed)
    assert says(lacks, "the page `court`: 2 people at most, with no exception, not 3: Selim, Bayezid, Ahmed")
    moved = {**ahmed, "page": "war", "later": None}
    assert says(picked(book, *PICKS, moved), "the page `court` comes before `war` and writes `Ahmed`")
    moved["earlier"] = [{"page": "court", "why": "binds two already: Selim and Bayezid"}]
    assert picked(book, *PICKS, moved) == [], "a person moved off a page needs no later page"
    # with no later page that names them the person has no page, and so is not one of the story's people
    book.page("war").write_text("Selim marches against Bayezid.\n")
    assert says(picked(book, *PICKS, moved), "a word the text of `war` writes outside every link, not `Ahmed`")


def test_a_word_after_a_dash_is_another_word(book):
    book.page("court").write_text("Go-Shirakawa rules.\n")
    book.page("war").write_text("Shirakawa is long dead. Shirakawa again.\n")
    book.page("end").write_text("Shirakawa.\n")
    pick = {**PICKS[0], "name": "Shirakawa", "page": "war", "word": "Shirakawa",
            "later": {"page": "end", "word": "Shirakawa"}}
    assert picked(book, pick) == [], "the page of Go-Shirakawa is no page of Shirakawa"


def test_the_books_list_of_people_holds_the_names_and_asks_for_each_other_name(book, monkeypatch):
    monkeypatch.setattr(People, "book_names", lambda self: ["Selim"])
    assert says(picked(book, *PICKS), "the person `Bayezid`: a name of the book's list of people")
    monkeypatch.setattr(People, "book_names", lambda self: None)
    monkeypatch.setattr(People, "known_as", lambda self, name: [name, "the sultan"])
    book.page("court").write_text("The west waits for the sultan.\n")
    pick = {**PICKS[0], "page": "war", "later": {"page": "end", "word": "Selim"}}
    assert says(picked(book, pick), "the page `court` comes before `war` and writes `the sultan`")


# The names (6.2b, 7.1) ---------------------------------------------------------------------------------------------

def test_whole_names_lack_nothing_and_nobody_needs_no_file(book):
    settled(book)
    book.names().file.unlink()
    assert book.names().lacks() == [".plan/glossary/people-names.yaml is not written"]
    picked(book)
    assert book.names().lacks() == []


@pytest.mark.parametrize("change, line", [
    ({"id": "Selim"}, "an id of lowercase letters"),
    ({"wikidata": "8474"}, "`wikidata` as Q and digits, or none, not `8474`"),
    ({"entry": "old"}, "`entry` as new or existing, not `old`"),
    ({"also": None}, "its `also` as a list"),
    ({"not_same": None}, "its `not_same` as a list"),
    ({"also": []}, "the story's name `Selim` under `also`, since it is not the title"),
    ({"sources": []}, "at least one source"),
    ({"sources": [{"file": "content/a-story/nothing.txt", "quote": "Selim I was"}]}, "a file the book holds"),
    ({"sources": [{"file": "../outside.txt", "quote": "Selim I was"}]}, "a file the book holds"),
    ({"sources": [{"file": "content/a-story/.names-people/a.txt", "quote": "Selim the Grim"}]},
     "does not stand in that file"),
    ({"title": "Selim the Grim"}, "a quote that writes the title `Selim the Grim`"),
])
def test_the_names_say_what_a_person_lacks(book, change, line):
    picked(book, *PICKS)
    assert says(named(book, {**book.name_line("Selim"), **change}, book.name_line("Bayezid")), line)


def test_the_file_has_one_line_for_each_picked_person_and_no_other(book):
    picked(book, *PICKS)
    assert named(book, book.name_line("Selim")) == ["the person `Bayezid` of the picker's list: its line in the file"]
    book.found["Murad"] = ("murad-i", "Murad I", "Q3")
    lacks = named(book, book.name_line("Selim"), book.name_line("Bayezid"), book.name_line("Murad"))
    assert says(lacks, "the person `Murad`: no person of the picker's list has this name")
    twice = {**book.name_line("Bayezid"), "id": "selim-i"}
    assert says(named(book, book.name_line("Selim"), twice), "`selim-i` stands twice in the file")


def test_a_quote_keeps_its_letters_and_the_form_it_writes_stands_under_forms(book):
    """The spec's own example: the title is the book's spelling, and no fetched file decides it."""
    picked(book, PICKS[0])
    book.found["Selim"] = ("suleiman-i", "Suleiman the Magnificent", "Q8474")
    line = {**book.name_line("Selim"),
            "sources": [{"file": book.source("Süleyman the Magnificent, byname Süleyman I.\n"),
                         "quote": "Süleyman the Magnificent, byname"}]}
    assert says(named(book, line), "or a form of it that stands under `forms`")
    assert named(book, {**line, "forms": ["Süleyman the Magnificent"]}) == []


def test_an_id_of_a_person_is_no_term_of_the_story(book):
    picked(book, *PICKS)
    Terms(book.folder).file.write_text(yaml.safe_dump([{"id": "selim-i"}]))
    assert says(named(book, book.name_line("Selim"), book.name_line("Bayezid")), "an id that is no term")


def test_one_identifier_is_one_entry(book):
    """7.1, checks 1 and 2: a person whose identifier the book has is that entry, and no second folder."""
    picked(book, *PICKS)
    book.write_entry("selim-the-grim", "Selim the Grim", "Q1")
    lacks = named(book, book.name_line("Selim"), book.name_line("Bayezid"))
    assert says(lacks, "the book's entry `selim-the-grim` has the identifier Q1, so it is this person: give "
                       "`id: selim-the-grim` and `entry: existing`")
    book.write_entry("selim-yavuz", "Yavuz", "Q1")
    assert says(book.names().lacks(), "the book has 2 entries with the identifier Q1: selim-the-grim, selim-yavuz")


def test_an_existing_entry_is_a_reviewed_person_with_the_same_identifier_and_title(book):
    """7.1, check 3. "Reviewed" is read from the disk: the book's names hold the entry's portrait."""
    picked(book, *PICKS)
    existing = book.name_line("Selim", "existing")
    assert says(named(book, existing, book.name_line("Bayezid")), "an entry folder of the book that says `kind: person`")
    book.write_entry("selim-i", "Selim I", "Q1", ["Selim"])
    assert says(book.names().lacks(), "the entry `selim-i` has not passed its review yet")
    glossary.names_file(book.folder).write_text('"selim-i-portrait": "none"\n')
    assert book.names().lacks() == []
    assert says(named(book, {**existing, "wikidata": "Q9"}, book.name_line("Bayezid")), "the identifier of the entry")
    assert says(named(book, {**existing, "title": "Selim"}, book.name_line("Bayezid")), "the title of the entry")


def test_a_matching_name_is_answered(book):
    """7.1, check 4: the check holds that the answer is there, and never judges it."""
    picked(book, *PICKS)
    book.write_entry("selim-ii", "Selim II", "Q7", ["Selim"])
    lines = [book.name_line("Selim"), book.name_line("Bayezid")]
    assert says(named(book, *lines), "the book's entry `selim-ii` is called `Selim` too")
    lines[0]["not_same"] = [{"id": "selim-ii"}]
    assert says(named(book, *lines), "each entry of `not_same` as an id and a why")
    lines[0]["not_same"] = [{"id": "selim-ii", "why": "this is Selim I, his grandfather"}]
    assert named(book, *lines) == []


def test_a_new_id_is_free_or_this_storys_own(book):
    """7.1, check 5, as it can be read from the disk: a folder under a new id is a term's, another story's, or
    this story's own writer's work."""
    picked(book, *PICKS)
    (book.entries / "selim-i").mkdir()
    (book.entries / "selim-i" / "entry.yaml").write_text("title: Selim\nsources: [P]\n")
    lines = [book.name_line("Selim"), book.name_line("Bayezid")]
    assert says(named(book, *lines), "`selim-i` is the entry of a term")
    book.write_entry("selim-i", "Selim I", "Q5")
    assert says(named(book, *lines), "the folder `selim-i` holds the identifier Q5, not Q1")
    book.write_entry("selim-i", "Selim I", "Q1")
    assert named(book, *lines) == [], "its own writer's folder, on a second round"
    book.add_story("b-story", {"010-one": "Selim.\n"})
    glossary.people_names_file(book.root / "content" / "b-story").write_text(
        yaml.safe_dump([{"name": "Selim", "id": "selim-i", "entry": "new"}]))
    assert says(book.names().lacks(), "the book has the entry `selim-i`, which another story made")


# The entries (6.3) -------------------------------------------------------------------------------------------------

def written(book):
    settled(book)
    book.write_entry("selim-i", "Selim I", "Q1", ["Selim"])
    book.write_entry("sehzade-bayezid", "Şehzade Bayezid", "Q2", ["Bayezid"])
    book.bind("court", "Selim", "selim-i")
    book.bind("court", "Bayezid", "sehzade-bayezid")
    return book.people_entries()


def test_whole_entries_lack_nothing_and_every_check_holds_after_the_writer(book):
    entries = written(book)
    assert entries.lacks() == []
    # the second round: the list finds its word inside the person's own link, and the names their own folders
    assert People(book.folder).lacks() == [] and book.names().lacks() == []
    glossary.names_file(book.folder).write_text('"selim-i-portrait": "none"\n"sehzade-bayezid-portrait": "none"\n')
    assert book.names().lacks() == [], "and once more after the images are placed"


@pytest.mark.parametrize("change, line", [
    ({"kind": "term"}, "`kind: person` in entry.yaml"),
    ({"title": "Selim"}, "`title` in entry.yaml as the names file gives it, `Selim I`"),
    ({"wikidata": "Q9"}, "`wikidata` in entry.yaml as the names file gives it, `Q1`"),
    ({"also": []}, "the name `Selim` under `also` in entry.yaml"),
    ({"born": ""}, "its `born` in entry.yaml"),
    ({"sources": []}, "its `sources` in entry.yaml"),
    ({"died": ""}, "one of `died` and `living: true`"),
    ({"living": True}, "one of `died` and `living: true`"),
    ({"role": "x" * 81}, "a `role` of 80 characters at most, not 81"),
    ({"died": 1520}, "`died` in entry.yaml as a line of words"),
])
def test_the_entries_say_what_a_persons_entry_lacks(book, change, line):
    written(book)
    file = book.entries / "selim-i" / "entry.yaml"
    file.write_text(yaml.safe_dump({**yaml.safe_load(file.read_text()), **change}, allow_unicode=True))
    assert says(book.people_entries().lacks(), line)


def test_a_living_person_has_no_year_of_death(book):
    written(book)
    file = book.entries / "selim-i" / "entry.yaml"
    meta = yaml.safe_load(file.read_text())
    del meta["died"]
    file.write_text(yaml.safe_dump({**meta, "living": True}, allow_unicode=True))
    assert book.people_entries().lacks() == []


P = "A paragraph of his deeds."
M = "<!-- life -->"


@pytest.mark.parametrize("text, line", [
    (f"{P}\n\n@image x-portrait\n\n@image b\n\n@image c\n", "2 images at most, each a line `@image <name>`, not 3"),
    (f"{P}\n\n@image a-likeness\n", "its first image after its first paragraph, as the line `@image x-portrait`"),
    (f"@image x-portrait\n\n{P}\n", "its first image after its first paragraph"),
    (f"{P}\n\n@image x-portrait\n" + f"\n{P}\n" * 5, "1 to 5 paragraphs, not 6"),
    # the mark of an earlier shape, and any other comment: the text is written again
    (f"{P}\n\n@image x-portrait\n\n{M}\n\n{P}\n", f"no comment, and it has 1: the mark `{M}` is no longer used"),
    (f"{P}\n\n@image x-portrait\n\n{M}\n{P}\n", "no comment, and it has 1"),
    (f"{P}\n\n@image x-portrait\n\n{P} <!-- a note -->\n\n{M}\n", "no comment, and it has 2"),
    (f"{P}\n\n@image x-portrait\n\n### Life\n\n{P}\n", "A person's text is paragraphs and `@image` lines"),
    (f"{P}\n\n@image x-portrait\n\n## Works\n\n{P}\n", "no block that starts as a heading, a list or a quote"),
    (f"{P}\n\n@image x-portrait\n\n- a list\n", "no block that starts as a heading"),
    (f"{P}\n\n@image x-portrait\n\n> a quote\n", "no block that starts as a heading"),
    (f"{P}\n\n@image x-portrait\n\n**Life**\n\n{P}\n", "no block that starts as a heading"),
    (f"{P}\n\n@image x-portrait\n\n__His life__\n\n{P}\n", "no block that starts as a heading"),
    (f"{P}\n\n@image x-portrait\n\nLife\n----\n\n{P}\n", "no block that starts as a heading"),
    (f"{P}\n\n@image x-portrait\n\nLife\n===\n\n{P}\n", "no block that starts as a heading"),
    (f"{P}\n@image x-portrait\n", "an `@image` line that stands alone"),
    (f"{'word ' * 401}\n\n@image x-portrait\n", "400 words at most, not 401"),
])
def test_a_persons_text_is_counted_by_its_blocks(text, line):
    assert says(text_lacks(text, "x"), line)


def test_a_text_as_the_rules_give_it_lacks_nothing():
    assert text_lacks(TEXT.format(title="Selim I", id="x"), "x") == []
    assert text_lacks(f"*The Tale of the Heike* tells of him.\n\n@image x-portrait\n\n{P}\n\n@image x-seal\n", "x") == []
    assert text_lacks(f"{P}\n\n@image x-portrait\n", "x") == [], "one paragraph is a whole text"
    assert text_lacks(f"{P}\n\n{P}\n", "x") == [], "an entry with no image is allowed"
    assert text_lacks(f"{P}\n\n@image x-portrait\n" + f"\n{P}\n" * 4, "x") == [], "five paragraphs, no part marked"


def test_a_person_is_bound_once_on_the_page_of_the_list(book):
    entries = written(book)
    book.page("war").write_text("[Selim](#selim-i) marches against Bayezid.\n")
    assert entries.lacks() == ["the page `war`: [Selim](#selim-i) is no person of the list on this page: a person "
                               "is bound once a story, on the page the list names"]
    # twice on its own page is not once: the reviewer moves a binding, and never adds a second
    book.page("war").write_text("Selim marches.\n")
    book.page("court").write_text("[Selim](#selim-i) rules. [Bayezid](#sehzade-bayezid) waits for [Selim](#selim-i).\n")
    assert entries.lacks() == ["the person `selim-i`: the name bound once in the text of `court`, "
                               "[Selim](#selim-i), not 2 times"]
    book.page("court").write_text("Selim rules. Bayezid waits.\n")
    assert says(entries.lacks(), "the person `selim-i`: the name bound once in the text of `court`, "
                                 "[Selim](#selim-i), not 0 times")


def test_a_reviewer_moves_the_link_to_other_words_of_the_page_and_the_list_stands(book):
    entries = written(book)
    list_before = People(book.folder).fingerprint()
    book.page("court").write_text("[Sultan Selim](#selim-i) rules. [Bayezid](#sehzade-bayezid) waits.\n")
    assert entries.lacks() == [] and People(book.folder).lacks() == []
    assert People(book.folder).fingerprint() == list_before, "no review of the list opens"


def test_a_binding_in_neither_list_belongs_to_one_writer(book):
    """Of the people's writer where the folder says `kind: person`, of the terms' writer in every other case."""
    entries = written(book)
    Terms(book.folder).file.write_text("[]\n")
    book.write_entry("murad-i", "Murad I", "Q3")
    book.page("end").write_text("Selim wins. [Murad](#murad-i) and the [fleet](#fleet).\n")
    assert says(entries.lacks(), "the page `end`: [Murad](#murad-i) is no person of the list on this page")
    assert not says(entries.lacks(), "fleet")
    assert Entries(book.folder).lacks() == ["the page `end`: [fleet](#fleet) is no term of the list on this page"]


def test_the_storys_name_stands_in_the_entry(book):
    entries = written(book)
    book.write_entry("selim-i", "Selim I", "Q1", ["Selim"])
    assert entries.lacks() == []
    # an existing entry that another story made, under another name of the person
    lines = [book.name_line("Selim", "existing"), book.name_line("Bayezid")]
    book.write_entry("selim-i", "Selim I", "Q1", ["Yavuz"])
    glossary.names_file(book.folder).write_text('"selim-i-portrait": "none"\n')
    named(book, *lines)
    assert entries.lacks() == ["the person `selim-i`: the story's name `Selim` under `also` in its entry.yaml, since "
                               "it is not the entry's title"]


def test_a_folder_that_a_changed_pick_left_behind_is_named_and_reviewed_work_is_not(book):
    entries = written(book)
    book.write_entry("murad-i", "Murad I", "Q3")
    assert entries.lacks() == ["the folder content/shared/glossary/murad-i/ is a person no story's list names: "
                               "delete it"]
    (book.entries / "murad-i" / "i18n" / "stamps").mkdir(parents=True)
    assert entries.lacks() == [], "a folder with a stamp of a translation is nobody's to delete"
    (book.entries / "murad-i" / "i18n" / "stamps").rmdir()
    glossary.names_file(book.folder).write_text('"murad-i-portrait": "none"\n')
    assert entries.lacks() == [], "nor is one whose review passed"


def test_the_fingerprint_of_an_existing_entry_holds_its_identity_and_not_its_text(book):
    written(book)
    glossary.names_file(book.folder).write_text('"selim-i-portrait": "none"\n')
    named(book, book.name_line("Selim", "existing"), book.name_line("Bayezid"))
    entries = book.people_entries()
    before = entries.fingerprint()
    (book.entries / "selim-i" / "text" / "en.md").write_text("Another story's reviewer changed this.\n")
    assert entries.fingerprint() == before
    book.write_entry("selim-i", "Selim I", "Q1", ["Selim", "Yavuz"])
    assert entries.fingerprint() != before, "one more name under `also` is read"
    before = entries.fingerprint()
    (book.entries / "sehzade-bayezid" / "text" / "en.md").write_text("Its own new entry changed.\n")
    assert entries.fingerprint() != before


# The three faults of the terms' checks (6.6) -----------------------------------------------------------------------

def terms_story(book):
    Terms(book.folder).file.write_text(yaml.safe_dump([{"id": "corvus", "title": "Corvus", "what": "a bridge",
                                                        "page": "war", "word": "corvus", "entry": "new"}]))
    (book.entries / "corvus" / "text").mkdir(parents=True)
    (book.entries / "corvus" / "entry.yaml").write_text("title: Corvus\nsources: [P]\n")
    (book.entries / "corvus" / "text" / "en.md").write_text("A bridge.\n\n@image corvus-model\n")
    book.bind("war", "corvus", "corvus")
    return Entries(book.folder)


def test_a_text_that_binds_a_person_passes_the_terms_writers_check(book):
    entries = terms_story(book)
    assert entries.lacks() == []
    written(book)
    assert entries.lacks() == [], "a person's binding is the people's writer's"
    assert entries.own_bound() == {"war": [["corvus", "corvus"]]}


def test_the_fingerprint_of_a_story_with_terms_alone_is_the_one_it_always_was(book):
    """Byte for byte, or the finished reviews of every story with a glossary open again. And binding a person
    leaves it as it is."""
    entries = terms_story(book)
    paths = [book.entries / "corvus" / "entry.yaml", book.entries / "corvus" / "text" / "en.md"]
    old = digest({"bound": {"war": [["corvus", "corvus"]]}}, paths)
    assert entries.bound() == {"war": [["corvus", "corvus"]]}
    assert entries.fingerprint() == old
    written(book)
    assert entries.fingerprint() == old


def test_a_placeholder_the_book_holds_is_asked_of_no_second_story_and_never_written_over(book):
    terms_story(book)
    images = EntryImages(book.folder)
    assert images.asked() == ["corvus-model"]
    glossary.names_file(book.folder).write_text('"corvus-model": "corvus-cast-1a2b3c"\n')
    assert images.asked() == [] and images.placeholders() == ["corvus-model"]
    images.file.write_text("[]\n")
    assert images.lacks() == [], "its finder is asked for nothing"
    text = glossary.names_text(book.folder, {"corvus-model": "another-picture", "new-name": "none"})
    assert '"corvus-model": "corvus-cast-1a2b3c"' in text and '"new-name": "none"' in text


def test_an_entry_shows_an_image_of_the_book_and_never_one_of_a_story(book):
    """kitap shows an entry with the book's shared images alone. The story's own portrait is used again by
    moving its folder, which the book's image command does."""
    written(book)
    images = PersonImages(book.folder)
    assert images.asked() == ["selim-i-portrait", "sehzade-bayezid-portrait"]
    folder = book.folder / "shared" / "images" / "selim-portrait-c8f775"
    (folder / "i18n").mkdir(parents=True)
    (folder / "image.yaml").write_text("caption: Selim.\ncredit: A museum.\nfile: a.jpg\n")
    (folder / "a.jpg").write_bytes(b"jpg")
    tried = ["a likeness from life: none on Commons", "a miniature: no named figure", "a tomb: no free photograph"]
    images.file.write_text(yaml.safe_dump([{"placeholder": "selim-i-portrait", "image": "selim-portrait-c8f775",
                                            "moved": True},
                                           {"placeholder": "sehzade-bayezid-portrait", "image": "none",
                                            "tried": tried}]))
    assert images.lacks() == ["the placeholder `selim-i-portrait`: the image `selim-portrait-c8f775` is a folder of "
                              "the story, and an entry shows the book's images alone: add the picture with the "
                              "book's image command, with the same source and no story, which moves that folder "
                              "to content/shared/images/ as it is"]
    (book.root / "content" / "shared" / "images").mkdir(parents=True)
    folder.rename(book.root / "content" / "shared" / "images" / folder.name)
    assert images.lacks() == []


def test_a_list_with_no_entry_asks_no_finder_for_a_file(book):
    picked(book)
    assert PersonImages(book.folder).lacks() == []
    Terms(book.folder).file.write_text("[]\n")
    assert EntryImages(book.folder).lacks() == []


def test_the_command_prints_the_people_for_a_report(book):
    from sozluk.__main__ import people as command
    settled(book)
    lines = []
    command("a-story", root=book.root, out=lines.append)
    assert lines[0] == "Selim -> Selim I (selim-i, Q1, new)" and "    bound on: court, as `Selim`" in lines
    assert people.PER_STORY == 5 and people.PER_PAGE == 2


def test_a_none_names_three_kinds_of_search_in_the_list_where_its_reviewer_reads_them(book):
    """The finder's report goes to a log. What was tried stands in the list, and the check counts it."""
    written(book)
    images = PersonImages(book.folder)
    rows = [{"placeholder": "selim-i-portrait", "image": "none", "tried": ["a statue: none", "a coin: none"]},
            {"placeholder": "sehzade-bayezid-portrait", "image": "none"}]
    images.file.write_text(yaml.safe_dump(rows))
    assert images.lacks() == [
        "the placeholder `selim-i-portrait`: `none` takes what was tried, under `tried`: at least 3 kinds of "
        "search, each a line, not 2",
        "the placeholder `sehzade-bayezid-portrait`: `none` takes what was tried, under `tried`: at least 3 kinds "
        "of search, each a line, not 0"]
    three = ["a statue: none", "a coin: none", "a miniature: none"]
    images.file.write_text(yaml.safe_dump([{**row, "tried": three} for row in rows]))
    assert images.lacks() == []
    # an empty line is no search, and `moved` says one thing only
    images.file.write_text(yaml.safe_dump([{**rows[0], "tried": [*three[:2], " "]},
                                           {**rows[1], "tried": three, "moved": "yes"}]))
    assert len(images.lacks()) == 2 and "`moved: true`" in images.lacks()[1]
    # a term's image is asked for no such line
    terms_story(book)
    listed = EntryImages(book.folder)
    listed.file.write_text(yaml.safe_dump([{"placeholder": "corvus-model", "image": "none"}]))
    assert listed.lacks() == []


def test_a_story_whose_people_all_exist_asks_no_finder_for_a_list(book):
    written(book)
    glossary.names_file(book.folder).write_text('"selim-i-portrait": "none"\n"sehzade-bayezid-portrait": "none"\n')
    images = PersonImages(book.folder)
    # The entries are this story's own, their texts show an image, and no finder of this story answered: the
    # `none` of the book's names stands for "no picture was asked for", and the finder is asked.
    assert images.asked() == ["selim-i-portrait", "sehzade-bayezid-portrait"]
    lines = [{**line, "entry": "existing"} for line in book.names().read()]
    book.names().file.write_text(yaml.safe_dump(lines, allow_unicode=True))
    assert images.entries.folders() and images.asked() == [] and not images.file.exists()
    assert images.lacks() == []
    assert images.fingerprint(), "and its fingerprint is read with no list"


def test_two_people_of_one_story_who_share_a_name_are_asked_about_before_anything_is_written(book):
    picked(book, *PICKS)
    book.found["Bayezid"] = ("bayezid-ii", "Bayezid II", "Q9")
    book.source("Selim I was sultan. Bayezid II was his father.\n")
    lines = [{**book.name_line("Selim"), "also": ["Selim", "the Sultan"]},
             {**book.name_line("Bayezid"), "also": ["Bayezid", "the Sultan"]}]
    lacks = named(book, *lines)
    assert lacks == [
        "the person `Selim`: the person `bayezid-ii` of this file is called `the Sultan` too. Where the two are "
        "one person, the picker's list names them once. Where they are two, answer under `not_same` with "
        "`id: bayezid-ii` and why",
        "the person `Bayezid`: the person `selim-i` of this file is called `the Sultan` too. Where the two are "
        "one person, the picker's list names them once. Where they are two, answer under `not_same` with "
        "`id: selim-i` and why"]
    lines[0]["not_same"] = [{"id": "bayezid-ii", "why": "his father"}]
    lines[1]["not_same"] = [{"id": "selim-i", "why": "his son"}]
    assert named(book, *lines) == []
    # and the answers still hold once both folders stand
    book.write_entry("selim-i", "Selim I", "Q1", ["Selim", "the Sultan"])
    book.write_entry("bayezid-ii", "Bayezid II", "Q9", ["Bayezid", "the Sultan"])
    assert book.names().lacks() == []


def test_names_settled_in_another_checkout_wait_for_their_sources_and_ask_no_namer(book):
    """The fetched sources are not committed. With the list of addresses and no folder, a command brings them
    back. A folder that is there and lacks a file is the namer's."""
    import shutil
    settled(book)
    names = book.names()
    assert names.unfetched() == []
    (book.folder / "names-people.urls").write_text("https://example.org/a  # a history\n")
    shutil.rmtree(book.folder / ".names-people")
    assert names.unfetched() == ["content/a-story/.names-people/a.txt"]
    assert "fetch the addresses of content/a-story/names-people.urls" in names.fetch_line()
    (book.folder / ".names-people").mkdir()
    assert names.unfetched() == [] and any("a file the book holds" in line for line in names.lacks())


# The person's own form of the name ---------------------------------------------------------------------------------

@pytest.mark.parametrize("value, line", [
    (None, "`native` as a mapping with `text` and `lang`"),
    ("源 頼朝", "`native` as a mapping with `text` and `lang`"),
    ({"text": "源 頼朝"}, "`native` as a mapping with `text` and `lang`"),
    ({"text": " 源 頼朝", "lang": "ja"}, "one line with no space before or after it"),
    ({"text": "源\n頼朝", "lang": "ja"}, "one line with no space before or after it"),
    ({"text": "(源 頼朝)", "lang": "ja"}, "no parentheses or brackets"),
    ({"text": "源（頼朝）", "lang": "ja"}, "no parentheses or brackets"),
    ({"text": "Selim I", "lang": "tr"}, "that is not the title or another name of the person"),
    ({"text": "Yavuz", "lang": "tr"}, "that is not the title or another name of the person"),
    ({"text": "Selim", "lang": "tr"}, "a title that does not hold `Selim`"),
    ({"text": "源 頼朝", "lang": "Japanese"}, "`native.lang` as a language tag"),
    ({"text": "Sélim", "lang": "en"}, "`native.lang` that is not en"),
    ({"text": "源 頼朝", "lang": "tlh"}, "write the script as the second part of the tag, `tlh-Arab`"),
    ({"text": "بابر", "lang": "chg-Xxxx"}, "the table of scripts does not hold `chg-Xxxx`"),
    ({"text": "Zhū Xī", "lang": "zh"}, "in the script of `zh`"),
    ({"text": "朱熹", "lang": "zh-Latn"}, "in the script of `zh-Latn` (LATIN)"),
    ({"text": "1147", "lang": "ja"}, "`native.text` with a letter in it"),
    ({"text": "源 頼朝, 1147–1199", "lang": "ja"}, "as the name alone: letters, spaces and"),
    ({"text": "源/頼朝", "lang": "ja"}, "and not `/`"),
    ({"text": "源 Yoritomo", "lang": "ja"}, "8 of its letters are not, the first is `Y` (LATIN)"),
    ({"text": "Минамото", "lang": "ja"}, "in the script of `ja`"),
    ({"text": "سليم", "lang": "el"}, "in the script of `el` (GREEK)"),
])
def test_the_form_of_a_native_name_is_counted(value, line):
    assert says(native.shape_lacks(value, "en", "Selim I", ["Yavuz"]), line)


@pytest.mark.parametrize("text, lang", [
    ("源 頼朝", "ja"), ("みなもと の よりとも", "ja"), ("ミナモト・ヨリトモ", "ja"), ("佐々木", "ja"), ("源賴朝", "zh"),
    ("이순신", "ko"), ("李舜臣", "ko"), ("سليم", "ota"), ("Ἀλέξανδρος", "grc"), ("Пётр", "ru"), ("דוד", "he"),
    ("Napoléon", "fr"), ("Gaius Iulius Caesar", "la"), ("अशोक", "sa"), ("سليم اول", "ota-Arab"),
    ("بابر", "chg-Arab"), ("Zhū Xī", "zh-Latn"), ("Kamehameha ʻEkahi", "haw-Latn"), ("Jeanne d'Arc", "fr"),
    ("مُحَمَّد", "ar"), ("ᚼᛅᚱᛅᛚᛏᚱ", "non-Runr"), ("Anne-Marie", "fr"), ("源　頼朝", "ja"),
])
def test_a_name_in_the_script_of_its_language_lacks_nothing(text, lang):
    assert native.shape_lacks({"text": text, "lang": lang}, "en", "A Title", []) == []
    assert native.shape_lacks("none", "en") == []


def test_the_namer_gives_the_native_name_of_each_new_person_from_a_source(book):
    assert picked(book, *PICKS) == []
    file = book.source("Selim I was sultan. Selim I (سليم) ruled. Şehzade Bayezid was his brother.\n")
    selim, bayezid = book.name_line("Selim"), book.name_line("Bayezid")
    form = {"text": "سليم", "lang": "ota", "file": file, "quote": "Selim I (سليم) ruled."}

    def lacks(**change):
        line = {key: value for key, value in {**selim, **change}.items() if value is not ...}
        return named(book, line, bayezid)

    assert lacks(native=form, native_why=...) == []
    # the field alone is asked of a line that was settled before the rule, and none has its reason
    assert lacks(native=..., native_why=...) == [
        "the person `Selim`: its `native`, the name as the person's own world wrote it, with `text`, `lang`, "
        "`file` and `quote`, or `native: none` with a `native_why`. Only this field is asked: the rest of the "
        "line stands"]
    assert says(lacks(native="none", native_why=...), "a `native_why`")
    # its source: a file of the book, a quote that stands in it, and the form in the quote letter for letter
    assert says(lacks(native={"text": "سليم", "lang": "ota"}), "the source of `native`, as `file` and `quote`")
    assert says(lacks(native={**form, "file": "no/such.txt"}), "`native.file` as a file the book holds")
    assert says(lacks(native={**form, "quote": "Selim I (سليم) reigned."}), "does not stand in")
    assert says(lacks(native={**form, "quote": "Selim I was sultan."}), "a quote of `native` that writes `سليم`")
    assert says(lacks(native={**form, "lang": "el"}), "in the script of `el`")


def test_the_entry_holds_the_native_name_as_the_names_file_gives_it_and_its_text_does_not_write_it(book):
    assert picked(book, *PICKS) == []
    file = book.source("Selim I was sultan. Selim I (سليم) ruled. Şehzade Bayezid was his brother.\n")
    form = {"text": "سليم", "lang": "ota", "file": file, "quote": "Selim I (سليم) ruled."}
    assert named(book, {**book.name_line("Selim"), "native": form}, book.name_line("Bayezid")) == []
    for id, title in (("selim-i", "Selim I"), ("sehzade-bayezid", "Şehzade Bayezid")):
        book.write_entry(id, title, "Q1" if id == "selim-i" else "Q2")
    entries = book.people_entries()
    assert [line for line in entries.lacks() if "native" in line] == [
        "the person `selim-i`: `native` in entry.yaml as the names file gives it, "
        "`{'text': 'سليم', 'lang': 'ota'}`, with `text` and `lang` alone"]
    book.write_entry("selim-i", "Selim I", "Q1", native={"text": "سليم", "lang": "ota"})
    assert not any("native" in line for line in entries.lacks())
    text = book.entries / "selim-i" / "text" / "en.md"
    text.write_text(text.read_text().replace("Selim I", "Selim I (سليم)", 1))
    assert says(entries.lacks(), "a text that does not write `(سليم)`")

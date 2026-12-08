"""The glossary of a story as it is read from the disk (sozluk.glossary)."""

import pytest
import yaml

from sozluk import glossary
from sozluk.glossary import Entries, EntryImages, Terms

TERM = {"id": "corvus", "title": "Corvus", "what": "a boarding bridge", "page": "mylae", "word": "corvus",
        "entry": "new"}
TEXT = "The Romans sail to [Lipara](@lipara). They fit their ships with the corvus, a bridge.\n"


@pytest.fixture
def story(tmp_path):
    """A story of two pages in a book with an empty glossary."""
    folder = tmp_path / "content" / "a-story"
    for number, (page, text) in enumerate({"mylae": TEXT, "ecnomus": "A second battle at sea.\n"}.items(), 1):
        at = folder / "pages" / "010-sea" / f"0{number}0-{page}"
        (at / "text").mkdir(parents=True)
        (at / "page.yaml").write_text("date: 260 BC\n")
        (at / "text" / "en.md").write_text(text)
    (folder / ".plan" / "glossary").mkdir(parents=True)
    return folder


def write(story, *terms):
    Terms(story).file.write_text(yaml.safe_dump(list(terms)))


def entry(story, id="corvus", text="A boarding bridge.\n\n@image corvus-model\n", sources=("Polybius 1.22",)):
    folder = glossary.entries_dir(story) / id
    (folder / "text").mkdir(parents=True, exist_ok=True)
    (folder / "entry.yaml").write_text(yaml.safe_dump({"title": id.title(), "sources": list(sources)}))
    (folder / "text" / "en.md").write_text(text)


def bind(story, word="corvus", id="corvus"):
    text = glossary.pages(story)["mylae"] / "text" / "en.md"
    text.write_text(text.read_text().replace(f"the {word}", f"the [{word}](#{id})"))


def test_the_books_folders_are_found_from_the_story(story, tmp_path):
    assert glossary.root(story) == tmp_path
    assert glossary.entries_dir(story) == tmp_path / "content" / "shared" / "glossary"


def test_a_page_is_named_by_its_folder_without_the_number(story):
    assert list(glossary.pages(story)) == ["mylae", "ecnomus"]
    assert glossary.unwritten(story) == []


def test_a_whole_list_lacks_nothing(story):
    write(story, TERM)
    assert Terms(story).lacks() == []


@pytest.mark.parametrize("change, says", [
    ({"page": "zama"}, "a page of the story"),
    ({"word": "raven"}, "a word the text of `mylae` writes"),
    ({"word": "Lipara"}, "outside any other link"),
    ({"id": "Corvus"}, "lowercase letters"),
    ({"entry": "existing"}, "an entry folder of the book"),
    ({"what": ""}, "its `what`"),
])
def test_the_list_says_what_a_term_lacks(story, change, says):
    write(story, {**TERM, **change})
    assert any(says in line for line in Terms(story).lacks())


def test_a_word_that_yaml_would_read_as_a_value_stays_a_word(story):
    Terms(story).file.write_text("- {id: no, title: No, what: a refusal, page: mylae, word: no, entry: new}\n")
    assert Terms(story).ids() == ["no"]


def test_a_page_holds_three_terms_at_most_and_a_term_one_page(story):
    words = ["Romans", "ships", "corvus", "bridge"]
    write(story, *({**TERM, "id": word.lower(), "word": word} for word in words))
    assert any("3 terms at most, not 4" in line for line in Terms(story).lacks())
    write(story, TERM, {**TERM, "word": "bridge"})
    assert any("one entry in the list" in line for line in Terms(story).lacks())


def test_the_entries_lack_their_folder_then_their_binding_then_nothing(story):
    write(story, TERM)
    lacks = Entries(story).lacks()
    assert any("its entry.yaml" in line for line in lacks) and any("bound in the text of `mylae`" in line for line in lacks)
    entry(story)
    assert Entries(story).lacks() == ["the term `corvus`: the word `corvus` bound in the text of `mylae`, [corvus](#corvus)"]
    bind(story)
    assert Entries(story).lacks() == []
    assert Entries(story).bound() == {"mylae": [["corvus", "corvus"]]}


def test_a_binding_that_is_no_term_of_the_list_is_said(story):
    write(story, TERM)
    entry(story)
    bind(story)
    text = glossary.pages(story)["mylae"] / "text" / "en.md"
    text.write_text(text.read_text().replace("a bridge", "a [bridge](#bridge)"))
    assert Entries(story).lacks() == ["the page `mylae`: [bridge](#bridge) is no term of the list on this page"]


def test_the_writers_fingerprint_follows_the_entry_and_the_bindings(story):
    write(story, TERM)
    entry(story)
    unbound = Entries(story).fingerprint()
    bind(story)
    bound = Entries(story).fingerprint()
    assert bound != unbound
    entry(story, text="A boarding bridge with a spike.\n\n@image corvus-model\n")
    assert Entries(story).fingerprint() != bound


def test_an_entry_has_one_image_and_one_only(story):
    write(story, TERM)
    bind(story)
    entry(story, text="A boarding bridge.\n")
    assert Entries(story).lacks() == ["the term `corvus`: one image in its text, a line `@image <name>`, not 0"]
    entry(story, text="A boarding bridge.\n\n@image corvus-model\n\n@image corvus-cast\n")
    assert Entries(story).lacks() == ["the term `corvus`: one image in its text, a line `@image <name>`, not 2"]
    entry(story)
    assert Entries(story).lacks() == []


def test_the_books_check_is_run_from_the_books_folder_with_the_storys_id(story, tmp_path):
    class Echoed(Entries):
        check = ("sh", "-c", 'echo "waiting: an image"; echo "ok"; echo "$0 in $(basename "$PWD")"')

    assert Echoed(story).check_lacks() == [f"the book's check: a-story in {tmp_path.name}"]


def test_the_images_of_the_entries_are_listed_and_then_named(story):
    write(story, TERM)
    entry(story, text="A boarding bridge.\n\n@image corvus-model\n")
    images = EntryImages(story)
    assert images.placeholders() == ["corvus-model"]
    assert images.lacks() == [".plan/glossary/images.yaml is not written"]
    images.file.write_text("[]\n")
    assert images.lacks() == ["an entry for the placeholder `corvus-model`"]
    images.file.write_text("- placeholder: corvus-model\n  image: none\n")
    assert images.lacks() == [] and images.listed() == {"corvus-model": "none"}
    assert images.standing() == ["corvus-model"]
    glossary.names_file(story).write_text(glossary.names_text(story, images.listed()))
    assert glossary.names(story) == {"corvus-model": "none"} and images.standing() == []


def test_a_listed_image_is_a_whole_folder_of_the_book(story):
    write(story, TERM)
    entry(story, text="A boarding bridge.\n\n@image corvus-model\n")
    images = EntryImages(story)
    images.file.write_text("- placeholder: corvus-model\n  image: corvus-cast\n")
    assert images.lacks() == ["the placeholder `corvus-model`: an image folder of its id, or `none`, not `corvus-cast`"]
    folder = story.parent / "shared" / "images" / "corvus-cast"
    folder.mkdir(parents=True)
    (folder / "image.yaml").write_text("caption: A cast.\nfile: cast.jpg\n")
    before = images.fingerprint()
    assert images.lacks() == ["the image `corvus-cast`: its `credit` in image.yaml", "the image `corvus-cast`: its file `cast.jpg`"]
    (folder / "image.yaml").write_text("caption: A cast.\ncredit: A museum.\nfile: cast.jpg\n")
    (folder / "cast.jpg").write_bytes(b"jpg")
    assert images.lacks() == [] and images.fingerprint() != before


def test_the_names_of_another_storys_entries_stay(story):
    glossary.names_file(story).parent.mkdir(parents=True, exist_ok=True)
    glossary.names_file(story).write_text('"maniple-relief": "maniple-relief-3f9a1c"\n')
    text = glossary.names_text(story, {"corvus-model": "none"})
    assert '"maniple-relief": "maniple-relief-3f9a1c"' in text and '"corvus-model": "none"' in text

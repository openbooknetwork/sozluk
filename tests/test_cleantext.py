"""A glossary link is no part of a text's work: the fingerprint and the checks read the word alone."""

from sozluk import cleantext
from sozluk.disk import digest

PLAIN = "The Romans fit their ships with the corvus, a bridge 11 metres long. They sail to [Lipara](@lipara).\n"
BOUND = PLAIN.replace("the corvus", "the [corvus](#corvus)")


def test_a_bound_word_is_read_as_the_word_and_another_link_stays():
    assert cleantext.clean(BOUND) == PLAIN
    assert cleantext.clean(PLAIN) == PLAIN


def test_binding_a_word_keeps_the_fingerprint_of_a_text(tmp_path):
    text = tmp_path / "en.md"
    text.write_text(PLAIN)
    before = digest({"sources": ["Polybius"]}, [text])
    text.write_text(BOUND)
    assert digest({"sources": ["Polybius"]}, [text]) == before
    text.write_text(PLAIN.replace("11 metres", "12 metres"))
    assert digest({"sources": ["Polybius"]}, [text]) != before


def test_binding_a_word_keeps_the_fingerprint_of_a_folder(tmp_path):
    folder = tmp_path / "phase"
    (folder / "text").mkdir(parents=True)
    (folder / "page.yaml").write_text("id: phase\n")
    (folder / "text" / "en.md").write_text(PLAIN)
    before = digest({}, [folder])
    (folder / "text" / "en.md").write_text(BOUND)
    assert digest({}, [folder]) == before


def test_a_path_that_binds_nothing_is_given_as_it_is(tmp_path):
    text = tmp_path / "en.md"
    text.write_text(PLAIN)
    with cleantext.clean_paths([text, tmp_path / "missing.md"]) as paths:
        assert paths == [text, tmp_path / "missing.md"]

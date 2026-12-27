"""The translation of a glossary (sozluk.translation): its entries as a unit of lisan, and its tasks in a book's one
workflow `translation`, run with a stand-in for Cloudflare, for kitap and for each agent."""

from pathlib import Path

import lisan
import pytest
import requests
import yaml
from book import AGENTS, DONE, ENTRIES, FORMS, PAGES, STORY, TERMS, UNSOURCED, Book, Cutter, label, sources
from lisan import constraints, doors, draft

from sozluk import AGENTS as NOTES
from sozluk.translation import GlossaryEntries

DAY = 86400
# the pages of the stand-in book with no word bound: a story that has no glossary
PLAIN = {page: text.replace("[corvus](#corvus)", "corvus").replace("[quinquereme](#quinquereme)", "quinquereme")
         for page, text in PAGES.items()}
REFUSED = "2 texts bind a glossary word, and no task of this run translates the story's glossary"


def idle(book, tasks):
    """An agent that does nothing."""


# The unit ------------------------------------------------------------------------------------------------------------

def test_a_test_cannot_reach_the_network():
    with pytest.raises(AssertionError, match="reached for the network"):
        requests.get("https://example.com", timeout=1)


def test_an_entry_is_a_text_in_a_home_of_its_own(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    unit = book.glossary()
    assert [(text.id, text.home) for text in unit.texts()] == [("text", book.entries / "corvus"),
                                                              ("text", book.entries / "quinquereme")]
    assert unit.texts()[0].target("tr") == book.entries / "corvus" / "text" / "tr.md"
    assert unit.homes() == [book.entries / "corvus", book.entries / "quinquereme"]
    assert unit.covers_bindings and unit.name != STORY, "the pages and the entries each have a lock of their own"
    # a term whose English entry is not written yet is no text, and the tasks wait for it
    (book.entries / "corvus" / "text" / "en.md").unlink()
    assert unit.unwritten() == ["corvus"] and len(unit.texts()) == 1


def test_a_story_with_no_list_of_terms_has_no_entries_and_covers_no_binding(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch, glossary=False)
    unit = book.glossary()
    assert unit.texts() == [] and not unit.covers_bindings and unit.settled("tr")
    # It owns no problem of kitap's and adds nothing to the key of the work: its reviewer is no task of the run.
    binding = {"where": "pages/020-land", "kind": "terms", "line": "glossary ids differ"}
    assert not unit.owns("tr", binding) and unit.at_rest("tr") and unit.extra_fingerprint("tr") == ""
    with pytest.raises(LookupError):
        GlossaryEntries(book.root, "no-such-story")


def test_an_entry_is_held_while_its_term_is_unsourced_or_has_no_key(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch, forms=None)
    unit = book.glossary()
    corvus, quinquereme = unit.texts()
    assert unit.held("tr") == {corvus: "corvus: i18n/terms/tr.yaml is not written",
                               quinquereme: "quinquereme: i18n/terms/tr.yaml is not written"}
    assert unit.missing("tr") == [], "a held entry is not missing"
    # nobody looked for the two terms yet, so the glossary is not done: the finder of the run is asked first
    assert unit.terms_lacking("tr") == ["corvus", "quinquereme"] and not unit.settled("tr") and not unit.at_rest("tr")
    book.forms("tr", {"corvus": UNSOURCED, "quinquereme": UNSOURCED})
    assert unit.terms_lacking("tr") == [] and len(unit.held("tr")) == 2 and unit.settled("tr")
    # `unsourced` is the finder's answer, and a reviewer reads it: a glossary that is all held back is not at rest
    assert not unit.at_rest("tr")
    book.forms("tr", None)
    book.forms("tr", {"corvus": FORMS["corvus"], "quinquereme": UNSOURCED})
    assert unit.held("tr") == {quinquereme: "quinquereme: its term is unsourced in i18n/terms/tr.yaml"}
    assert unit.missing("tr") == [corvus] and unit.worked("tr") == ["corvus"]
    book.forms("tr", {"corvus": FORMS["corvus"]})
    assert unit.held("tr") == {quinquereme: "quinquereme: it has no term in i18n/terms/tr.yaml"}
    # the term is found: the entry is missing again
    book.forms("tr", FORMS)
    assert unit.held("tr") == {} and unit.missing("tr") == [corvus, quinquereme]
    # the terms of one language hold nothing of another
    assert len(unit.held("de")) == 2
    # Only the status of a term that was found makes a term one that is given on: nothing here holds a term
    # against its sources, so a name typed with no status, or with another, holds its entry back.
    for status in ({}, {"status": "draft"}):
        book.forms("tr", {**FORMS, "corvus": {"name": "korvus", **status}})
        assert unit.held("tr") == {corvus: "corvus: its term has no status of a term that was found, sourced or "
                                           "single, in i18n/terms/tr.yaml"}
    book.forms("tr", {**FORMS, "corvus": {"name": "korvus", "status": "single"}})
    assert unit.held("tr") == {}


def test_a_terms_file_that_cannot_be_read_holds_every_entry_and_never_raises(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    file, unit = book.root / "i18n" / "terms" / "tr.yaml", book.glossary()
    line = "i18n/terms/tr.yaml cannot be read as a mapping"
    # a quote inside a quoted value, as a copied sentence can have it, and a file that is a list
    for broken in ('corvus: {name: "the "korvus""}\n', "- corvus\n"):
        file.write_text(broken)
        assert unit.forms("tr") == {} and unit.terms_problem("tr").startswith(line)
        # no entry has a key: each is held back, so nothing of the glossary is written or stamped
        assert len(unit.held("tr")) == 2 and unit.terms_lacking("tr") == ["corvus", "quinquereme"]
        assert not unit.settled("tr") and unit.missing("tr") == []
        assert len(unit.term_faults("tr")) == 1 and unit.term_faults("tr")[0].startswith(line)
        assert unit.terms_digest("tr"), "the fingerprint of the finder's work never raises"
    # an empty file, or one of comments alone, holds no term and is no fault
    for empty in ("", "# the terms of tr\n"):
        file.write_text(empty)
        assert unit.forms("tr") == {} and unit.terms_problem("tr") is None
        assert unit.term_faults("tr") == [] and unit.terms_lacking("tr") == ["corvus", "quinquereme"]
    # a story with no glossary reads no terms file, so that file stops no run of it
    file.write_text("corvus: [\n")
    (book.folder / ".plan" / "glossary" / "terms.yaml").unlink()
    unit = book.glossary()
    assert unit.held("tr") == {} and unit.at_rest("tr") and unit.settled("tr") and unit.unready() is None
    assert unit.term_faults("tr") == []


def test_the_strings_of_an_entry_are_its_title(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch, forms={"corvus": FORMS["corvus"]})
    unit = book.glossary()
    file = "content/shared/glossary/corvus/i18n/tr.yaml"
    assert unit.strings_lacking("tr") == [f"{file} is not written"], "a held entry is asked for no title"
    (book.root / file).parent.mkdir()
    for text, lacks in (("entry.title: ''\n", [f"{file}: entry.title has no value"]), ("entry: [\n", None),
                        ("entry.title: korvus\n", []), ("entry:\n  title: korvus\n", []),
                        # the title is the term of the terms file, letter for letter
                        ("entry.title: Korvus\n", [
                            f'{file}: entry.title is "Korvus", and the term of i18n/terms/tr.yaml is "korvus": '
                            "write the term as the title, and in the entry's text"])):
        (book.root / file).write_text(text)
        assert unit.strings_lacking("tr") == ([f"{file} cannot be read as a mapping"] if lacks is None else lacks)
    assert unit.catalogues("tr") == [book.root / file]


def test_a_model_is_given_the_term_of_each_entry_its_text_names(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch, forms={**FORMS, "quinquereme": {"name": "Quinquereme", "status": "sourced"}})
    unit = book.glossary()
    assert unit.names_in("The Corvus was a bridge.", "tr") == [("Corvus", "korvus")]
    # The title is matched as it is written, as a name is. Which sense a word has in a sentence is no question
    # for code: `corvus` in small letters may be the thing or another, and a model is told nothing for it.
    assert unit.names_in("The corvus of the legend was a raven.", "tr") == []
    # In the entry's own text the word is the entry's thing, in whatever letters: whole, or a paragraph of it.
    assert unit.names_in(ENTRIES["corvus"], "tr") == [("Corvus", "korvus")]
    assert unit.names_in("A corvus was a boarding bridge.", "tr") == [("Corvus", "korvus")]
    # a term that is the English title tells a model nothing, and a title inside another word is not the title
    assert unit.names_in("The Quinquereme.", "tr") == [] and unit.names_in("The Corvuses.", "tr") == []
    assert unit.names_in("The Corvus.", "de") == []


def test_a_binding_lacks_until_a_word_is_bound_or_the_term_is_left_unbound(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    unit = book.glossary()
    mylae, ecnomus = book.page("mylae", "tr"), book.page("ecnomus", "tr")
    assert unit.pages_lacking("tr") == [str(mylae.relative_to(book.root)), str(ecnomus.relative_to(book.root))]
    assert unit.bindings_lacking("tr") == [], "a page with no text is waited for, and asked for no binding"
    mylae.write_text("Gemilere korvus takılır.\n")
    ecnomus.write_text("Beşli, hattın gemisiydi.\n")
    before = unit.bindings_digest("tr")
    assert unit.bindings_lacking("tr") == [f"{mylae.relative_to(book.root)} binds no word to #corvus",
                                           f"{ecnomus.relative_to(book.root)} binds no word to #quinquereme"]
    mylae.write_text("Gemilere [korvus](#corvus) takılır.\n")
    unit.unbound_file.write_text(yaml.safe_dump({"tr": {"quinquereme": "the sentence names the ship by its rowers"}}))
    assert unit.bindings_lacking("tr") == [] and unit.bound("tr") == {"corvus": ["korvus"], "quinquereme": []}
    assert unit.bindings_digest("tr") != before, "a binding asks for a review, though no stamp sees it"
    assert unit.bindings_lacking("de") == [] and unit.unbound("de") == {}
    # a line with no reason is no decision: the binding is asked for again
    unit.unbound_file.write_text(yaml.safe_dump({"tr": {"quinquereme": None, "corvus": "  "}}))
    assert unit.unbound("tr") == {} and len(unit.bindings_lacking("tr")) == 1
    # A binding in any text of the story is in the digest, not that of each term's own page alone: kitap's
    # check refuses a binding the English does not have, wherever it stands.
    before = unit.bindings_digest("tr")
    book.page("land", "tr").write_text("The [army](#corvus) marched.\n")
    assert unit.bindings_digest("tr") != before and unit.extra_fingerprint("tr") == unit.bindings_digest("tr")


def test_kitaps_problems_of_the_glossary_are_its_own_and_those_of_a_held_entry_stand(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch, forms={"corvus": FORMS["corvus"]})
    unit = book.glossary()
    binding = {"where": "pages/010-sea/020-ecnomus", "kind": "terms", "line": "glossary ids none"}
    title = {"where": "content/shared/glossary/quinquereme/i18n/tr.yaml", "kind": "catalogue", "line": "1 empty"}
    years = {"where": "content/shared/glossary/corvus", "kind": "years", "line": "260"}
    page = {"where": "pages/010-sea/020-ecnomus", "kind": "paragraphs", "line": "2 paragraphs"}
    assert [unit.owns("tr", problem) for problem in (binding, title, years, page)] == [True, True, True, False]
    assert not unit.at_rest("tr")
    # quinquereme is held back: its page binds no word to it, and it has no title
    book.page("ecnomus", "tr").write_text("Beşli, hattın gemisiydi.\n")
    assert unit.accepts("tr", binding) and unit.accepts("tr", title)
    assert not unit.accepts("tr", years) and not unit.accepts("tr", page)
    # a binding the English does not have is accepted for no reason, and so is one that lacks with no reason
    book.page("ecnomus", "tr").write_text("[Beşli](#corvus), hattın gemisiydi.\n")
    assert not unit.accepts("tr", binding)
    book.forms("tr", FORMS)
    book.page("ecnomus", "tr").write_text("Beşli, hattın gemisiydi.\n")
    assert not unit.accepts("tr", binding) and not unit.accepts("tr", title)
    unit.unbound_file.write_text(yaml.safe_dump({"tr": {"quinquereme": "no word for it"}}))
    assert unit.accepts("tr", binding)


# The workflow --------------------------------------------------------------------------------------------------------

NAMES = {"read-budget": "overseer", "translate-pages-cloudflare": "overseer",
         "translate-entries-cloudflare": "overseer", "list-language": "overseer",
         "translate-pages-strings-claude": "translator-{lang}", "translate-strings-claude": "translator-{lang}",
         "review-translation": "translation-reviewer-{lang}",
         "translate-entries-claude": "glossary-translator-{lang}",
         "finish-entries-claude": "glossary-translator-{lang}",
         "find-entry-terms": "glossary-name-finder-{lang}",
         "review-entries-translation": "glossary-translation-reviewer-{lang}", "check-translation": "overseer",
         "stamp": "overseer"}
BY_MODEL = {"read-budget", "translate-pages-cloudflare", "translate-strings-claude", "translate-entries-cloudflare",
            "finish-entries-claude"}
BY_AGENT = {"translate-pages-strings-claude", "translate-entries-claude"}
OF_THE_GLOSSARY = {name for name in NAMES if "entr" in name}


def test_the_starter_workflow_loads_the_tasks_of_both_units(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    workflow = book.load("cloudflare", "tr", "de")
    found = {(task.get_name(), getattr(task, "lang", None)): task for task in workflow.tasks}
    assert set(found) == {("read-budget", None), *((name, lang) for name in NAMES if name != "read-budget"
                                                    for lang in ("tr", "de"))}
    for (name, lang), task in found.items():
        assert task.get_agent_name() == NAMES[name].format(lang=lang)
        assert [type(unit).__name__ for unit in task.run_units()] == ["StoryPages", "GlossaryEntries"]
        own = [type(unit).__name__ for unit in task.units()]
        if name in OF_THE_GLOSSARY:
            assert own == ["GlossaryEntries"], name
        elif name in ("read-budget", "list-language", "check-translation", "stamp"):
            assert own == ["StoryPages", "GlossaryEntries"], name
        else:
            assert own == ["StoryPages"], name
    assert {name for (name, _), task in found.items() if not task.is_eligible()} == BY_AGENT
    by_agent = book.load("claude", "tr")
    assert {task.get_name() for task in by_agent.tasks if not task.is_eligible()} == BY_MODEL
    # one stamp, which waits for the reviewer of each unit
    stamp = found["stamp", "tr"]
    assert {seen.get_name() for seen in constraints.reviewers(stamp)} == {"review-translation",
                                                                         "review-entries-translation"}


def test_the_glossarys_tasks_are_no_part_of_a_run_while_the_story_has_no_list_of_terms(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch, glossary=False, pages=PLAIN)
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert {name for name, status in final.items() if status == "SKIPPED"} == {
        "translate-pages-strings-claude-tr", *(f"{name}-tr" for name in OF_THE_GLOSSARY)}
    assert set(final.values()) <= DONE, final
    assert "glossary-translator-tr" not in rounds.started and len(book.stamps(book.folder)) == 3


def test_a_story_that_binds_a_word_and_has_no_list_of_terms_is_refused(tmp_path, monkeypatch):
    for source in ("cloudflare", "claude"):
        book = Book(tmp_path / source, monkeypatch, glossary=False)
        rounds = book.rounds(source, "tr")
        final = rounds.go()
        assert rounds.started == [] and rounds.ran == [] and book.calls == [] and book.figures == 0
        assert set(final.values()) <= {"BLOCKED", "SKIPPED"}
        assert rounds.last["stamp-tr"][1] == REFUSED


def test_a_model_drafts_the_entries_and_agents_do_all_else(tmp_path, monkeypatch):
    """The whole chain with a model: Cloudflare writes the texts of the pages and of the entries, and nothing
    else. The titles and the bindings are the glossary translator's, both reviews are agents', and one stamp
    follows the two."""
    book = Book(tmp_path, monkeypatch)
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert rounds.ran == ["read-budget", "translate-pages-cloudflare-tr", "translate-entries-cloudflare-tr",
                          "list-language-tr", "check-translation-tr", "stamp-tr"]
    assert sorted(rounds.started) == ["glossary-translation-reviewer-tr", "glossary-translator-tr",
                                      "translation-reviewer-tr", "translator-tr"]
    # five texts, each sent once, and no binding was ever shown to the model
    assert len(book.calls) == 5 and not any("](#" in call for call in book.calls)
    assert ENTRIES["corvus"].strip().split("\n\n")[0] in "\n".join(book.calls)
    assert book.entry("corvus").read_text() == ENTRIES["corvus"]
    # the model wrote no title and bound no word: the agent did
    assert "[corvus](#corvus)" in book.page("mylae", "tr").read_text()
    assert "korvus" in (book.entries / "corvus" / "i18n" / "tr.yaml").read_text()
    # one stamp of kitap, and the stamps of each entry in its own folder
    assert [line for line in book.commands() if "--stamp" in line] == [f"i18n tr --story {STORY} --stamp"]
    assert set(book.stamps(book.folder)) == {"mylae", "ecnomus", "land"}
    assert set(book.stamps(book.entries / "corvus")) == {"text"}
    # the record of each folder is gone with its stamp
    assert not list(book.root.rglob("i18n/machine/tr.yaml"))
    # a second run finds nothing to do: no call, no agent, no build
    calls, commands = len(book.calls), len(book.commands())
    again = book.rounds("cloudflare", "tr")
    assert set(again.go().values()) <= DONE
    assert again.started == [] and again.ran == [] and len(book.calls) == calls and len(book.commands()) == commands


def test_the_one_stamp_waits_for_the_review_of_the_pages_and_for_the_review_of_the_entries(tmp_path, monkeypatch):
    for sleeper in ("translation-reviewer", "glossary-translation-reviewer"):
        book = Book(tmp_path / sleeper, monkeypatch)
        rounds = book.rounds("cloudflare", "tr", agents={**AGENTS, sleeper: idle})
        final = rounds.go()
        assert final["stamp-tr"] == "BLOCKED" and rounds.last["stamp-tr"][1] == "waits for the review of tr to pass"
        assert final["check-translation-tr"] == "BLOCKED" and not book.commands()
        assert book.stamps(book.folder) is None and book.stamps(book.entries / "corvus") is None
        # what a model wrote of an entry is on record in the entry's own folder until it is stamped
        assert [line["text"] for line in book.record(book.entries / "corvus")] == ["text"]
        assert len(book.record(book.folder)) == 3


def test_an_agent_translates_the_glossary_once_its_pages_stand(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    rounds = book.rounds("claude", "tr", agents={**AGENTS, "translator": idle})
    rounds.go()
    # the page that takes a binding has its translation first
    assert rounds.last["translate-entries-claude-tr"][:2] == (
        "BLOCKED", "2 pages that bind a word have no text in tr yet")
    assert "glossary-translator-tr" not in rounds.started
    rounds = book.rounds("claude", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert book.calls == [] and book.figures == 0, "an agent's run asks Cloudflare nothing"
    assert sorted(rounds.started) == ["glossary-translation-reviewer-tr", "glossary-translator-tr",
                                      "translation-reviewer-tr", "translator-tr"]
    assert set(book.stamps(book.entries / "quinquereme")) == {"text"}


def test_an_unsourced_term_stops_its_entry_and_nothing_else(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch, forms={"corvus": FORMS["corvus"], "quinquereme": UNSOURCED})
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    # four texts: the held entry was sent to no model, has no text and no title, and its word is not bound
    assert len(book.calls) == 4 and not book.entry("quinquereme").exists()
    assert not (book.entries / "quinquereme" / "i18n" / "tr.yaml").exists()
    assert "](#" not in book.page("ecnomus", "tr").read_text()
    # the pages and the other entry are stamped
    assert set(book.stamps(book.folder)) == {"mylae", "ecnomus", "land"}
    assert set(book.stamps(book.entries / "corvus")) == {"text"} and book.stamps(book.entries / "quinquereme") == {}
    # the signal of the glossary's tasks names the entry that is held back
    finish = next(task for task in rounds.workflow.tasks if task.get_name() == "finish-entries-claude")
    assert finish.agent_context()["held_back"] == ["quinquereme: its term is unsourced in i18n/terms/tr.yaml"]

    # The term is found. The next run works on that entry alone, beside pages and an entry that have their
    # stamps, and needs no word of the owner for it: the entry's own folder holds no reviewed text.
    book.forms("tr", FORMS)
    calls = len(book.calls)
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert len(book.calls) == calls + 1 and book.entry("quinquereme").exists()
    assert rounds.started == ["glossary-translator-tr", "glossary-translation-reviewer-tr"]
    assert "[quinquereme](#quinquereme)" in book.page("ecnomus", "tr").read_text()
    assert set(book.stamps(book.entries / "quinquereme")) == {"text"}


def test_a_term_left_unbound_on_purpose_holds_no_stamp(tmp_path, monkeypatch):
    def leaves_one(book, tasks):
        unit = book.glossary()
        unit.unbound_file.write_text(yaml.safe_dump({"tr": {"quinquereme": "the sentence has no word for it"}}))
        AGENTS["glossary-translator"](book, tasks)

    book = Book(tmp_path, monkeypatch)
    rounds = book.rounds("cloudflare", "tr", agents={**AGENTS, "glossary-translator": leaves_one})
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert "](#" not in book.page("ecnomus", "tr").read_text() and set(book.stamps(book.folder)) == {
        "mylae", "ecnomus", "land"}


def test_a_binding_kitap_refuses_comes_back_to_the_glossarys_reviewer_alone(tmp_path, monkeypatch):
    """kitap's check runs after both reviews passed. A page that binds a word its English does not bind is the
    glossary reviewer's to put right: the reviewer of the pages is not asked for it, and nothing is stamped."""
    def binds_one_more(book, tasks):
        AGENTS["glossary-translator"](book, tasks)
        book.page("land", "tr").write_text("The [army](#corvus) marched.\n")

    book = Book(tmp_path, monkeypatch)
    rounds = book.rounds("cloudflare", "tr", agents={**AGENTS, "glossary-translator": binds_one_more})
    final = rounds.go()
    assert final["stamp-tr"] == "BLOCKED" and rounds.last["stamp-tr"][1] == "kitap's check finds 1 problems in tr"
    assert not [line for line in book.commands() if "--stamp" in line]
    asked = {name: context for name, (status, _, context) in rounds.last.items() if status == "ACTION REQUIRED"}
    assert list(asked) == ["review-entries-translation-tr"]
    assert asked["review-entries-translation-tr"]["lacks"] == ["pages/020-land: terms: glossary ids differ"]


def test_the_stop_holds_the_agents_of_the_glossary_too(tmp_path, monkeypatch):
    """The day has room for the three pages and one entry. The run stops there: no agent starts, of the pages or
    of the glossary, and nothing is handed to an agent in a later run. The two entries are drafted side by
    side, so which of them got the room is not the test's to say."""
    book = Book(tmp_path, monkeypatch)
    book.room_for_the_pages_and_one_entry("tr")
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert len(book.calls) == 4 and [book.entry(id).exists() for id in ENTRIES].count(True) == 1
    assert rounds.started == [], "after a stop no agent starts"
    assert rounds.said.startswith(constraints.STOPPED) and "used up" in rounds.said
    for name in ("list-language-tr", "translate-strings-claude-tr", "finish-entries-claude-tr",
                 "review-translation-tr", "review-entries-translation-tr"):
        assert final[name] == "BLOCKED", (name, rounds.last[name])
    for name in ("list-language-tr", "translate-strings-claude-tr", "finish-entries-claude-tr"):
        assert rounds.last[name][1] == constraints.STOPPED, (name, rounds.last[name])
    assert final["translate-entries-cloudflare-tr"] == "FAILED" and book.stamps(book.folder) is None
    # an agent as the source gets none of the model's work
    later = book.rounds("claude", "tr")
    later.go()
    assert later.started == [] and later.last["stamp-tr"][1] == "tr was given to a model: 1 texts are left for it"
    # The next day the model goes on, with one call for the one entry that was left, and the agents follow.
    book.clock += DAY
    book.used = 0
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert len(book.calls) == 5 and all(book.entry(id).exists() for id in ENTRIES)
    assert set(book.stamps(book.entries / "quinquereme")) == {"text"}


def test_a_language_is_whole_before_the_next_one_starts(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    book.forms("de", FORMS)
    book.room_for_the_pages_and_one_entry("tr")
    rounds = book.rounds("cloudflare", "tr", "de")
    rounds.go()
    assert len(book.calls) == 4 and not list(book.root.rglob("text/de.md")), "no text of de while tr lacks an entry"


def test_an_entry_another_storys_run_drafted_is_not_settled_for_this_story(tmp_path, monkeypatch):
    """The record of an entry lies in the entry's folder. So a second story that binds the entry sees that a
    model wrote it and nobody read it, and its stamp waits for that review."""
    book = Book(tmp_path, monkeypatch)
    book.rounds("cloudflare", "tr", agents={**AGENTS, "glossary-translation-reviewer": idle}).go()
    other = book.root / "content" / "b-story"
    (other / "pages" / "010-fleet" / "text").mkdir(parents=True)
    (other / "pages" / "010-fleet" / "page.yaml").write_text("date: 256 BC\n")
    (other / "pages" / "010-fleet" / "text" / "en.md").write_text("A [corvus](#corvus) on each ship.\n")
    (other / ".plan" / "glossary").mkdir(parents=True)
    (other / ".plan" / "glossary" / "terms.yaml").write_text(yaml.safe_dump(
        [{**TERMS[0], "page": "fleet", "entry": "existing"}]))
    unit = GlossaryEntries(book.root, "b-story")
    assert unit.missing("tr") == [] and not unit.settled("tr")
    assert list(unit.recorded("tr")) == unit.texts()


# What a review of this work found -----------------------------------------------------------------------------

def asked(rounds):
    return {name: (message, context) for name, (status, message, context) in rounds.last.items()
            if status == "ACTION REQUIRED"}


def binds_a_word_in_a_page(book, tasks):
    """A translator of the pages that lays a binding into a page whose English has none."""
    AGENTS["translator"](book, tasks)
    book.page("land", "tr").write_text("The [army](#corvus) marched.\n")


def test_with_no_list_of_terms_a_binding_kitap_refuses_is_asked_of_the_pages_reviewer(tmp_path, monkeypatch):
    """A story with no glossary has no reviewer of one. A page of it that binds a word is refused by kitap's
    check, and that is asked of the reviewer of the pages, as it was before a glossary had tasks."""
    book = Book(tmp_path, monkeypatch, glossary=False, pages=PLAIN)
    rounds = book.rounds("cloudflare", "tr", agents={**AGENTS, "translator": binds_a_word_in_a_page})
    final = rounds.go()
    assert final["stamp-tr"] == "BLOCKED" and rounds.last["stamp-tr"][1] == "kitap's check finds 1 problems in tr"
    assert asked(rounds) == {"review-translation-tr": (
        "kitap's check finds 1 problems in tr",
        {**rounds.last["review-translation-tr"][2], "lacks": ["pages/020-land: terms: glossary ids differ"]})}


def lisan_starter():
    """lisan's starter workflow, which its repository holds and its package does not: it is beside an editable
    install, or in a checkout beside this one. With neither there is nothing to compare with."""
    for folder in (Path(lisan.__file__).parents[1] / "book", Path(__file__).parents[2] / "lisan" / "book"):
        if (folder / "workflows").is_dir():
            return folder
    pytest.skip("lisan's starter workflow is in no checkout beside this one")


def outcome(tmp_path, monkeypatch, template, source, room, agents):
    """What a run of a story with no list of terms comes to, as a launcher and the disk see it."""
    folder = {"pages alone": lisan_starter(), "with the glossary": None}[template]
    # one text at a time: the texts a day's room ends at are then the same in both books
    monkeypatch.setitem(draft.run.__kwdefaults__, "workers", 1)
    book = Book(tmp_path / template.replace(" ", "-") / source, monkeypatch, glossary=False, pages=PLAIN,
                **({"template": folder} if folder else {}))
    if room is not None:
        book.room_for("tr", room)
    rounds = book.rounds(source, "tr", agents={**AGENTS, **agents})
    final = rounds.go()
    of_the_glossary = {f"{name}-tr" for name in OF_THE_GLOSSARY}
    assert {name for name in final if name in of_the_glossary} == (of_the_glossary if folder is None else set())
    assert all(final[name] == "SKIPPED" for name in of_the_glossary & set(final))
    texts = {str(file.relative_to(book.root)): file.read_text() for file in sorted(book.root.rglob("text/tr.md"))}
    return {"tasks": {name: rounds.last[name][:2] for name in final if name not in of_the_glossary},
            "lacks": {name: (context or {}).get("lacks") for name, (_, _, context) in rounds.last.items()
                      if name not in of_the_glossary},
            "ran": rounds.ran, "started": sorted(rounds.started), "said": rounds.said, "calls": book.calls,
            "figures": book.figures, "commands": book.commands(), "texts": texts,
            "stamps": book.stamps(book.folder), "record": book.record(book.folder),
            "listed": (book.folder / "story.yaml").read_text()}


@pytest.mark.parametrize("source, room, agents", [
    ("cloudflare", None, {}),                                       # a whole run with a model
    ("claude", None, {}),                                           # a whole run with an agent
    ("cloudflare", 2, {}),                                          # the day ends after two pages
    ("cloudflare", 0, {}),                                          # the day has room for no text
    ("cloudflare", None, {"translation-reviewer": idle}),           # the review never passes
    ("cloudflare", None, {"translator": binds_a_word_in_a_page}),   # kitap's check brings the reviewer back
    ("claude", None, {"translator": idle}),                         # the translator writes nothing
], ids=["model", "agent", "stop", "no-room", "no-review", "check", "no-translator"])
def test_a_story_with_no_list_of_terms_runs_as_it_did_before_the_glossary_had_tasks(tmp_path, monkeypatch, source,
                                                                                   room, agents):
    """The same story, with no list of terms, in two books: one with lisan's own workflow, the tasks of the
    pages alone, as every story was translated before, and one with the workflow that has the glossary's tasks
    too. Task by task, run by run, agent by agent, call by call and file by file they come to the same."""
    before = outcome(tmp_path, monkeypatch, "pages alone", source, room, agents)
    now = outcome(tmp_path, monkeypatch, "with the glossary", source, room, agents)
    assert before["tasks"], "the run has tasks"
    for part in before:
        assert now[part] == before[part], part


def test_terms_all_marked_unsourced_are_read_by_the_reviewer_before_any_stamp(tmp_path, monkeypatch):
    """Every term was looked for and none was found: each entry has its key, marked `unsourced`. No text, no
    title and no binding is asked for, so the glossary's translator is not started. The answers are still the
    finder's work, and the reviewer reads them: one word in a file must not take a whole glossary past its
    review. That holds too where the session ends before the review, and a new one begins."""
    for source in ("cloudflare", "claude"):
        book = Book(tmp_path / source, monkeypatch, forms={id: UNSOURCED for id in ENTRIES})
        rounds = book.rounds(source, "tr", agents={**AGENTS, "glossary-translation-reviewer": idle})
        final = rounds.go()
        assert final["stamp-tr"] == "BLOCKED" and rounds.last["stamp-tr"][1] == "waits for the review of tr to pass"
        assert book.stamps(book.folder) is None and not book.commands()
        # a new session, as after a crash or the launcher's limit
        rounds = book.rounds(source, "tr")
        final = rounds.go()
        assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                             if status not in DONE}
        assert rounds.started == ["glossary-translation-reviewer-tr"]
        reviewer = next(task for task in rounds.workflow.tasks if task.get_name() == "review-entries-translation")
        assert "find-entry-terms" in {task.get_name() for task in reviewer.reviewed_tasks}
        assert len(book.calls) == (3 if source == "cloudflare" else 0)
        assert set(book.stamps(book.folder)) == {"mylae", "ecnomus", "land"} and not book.entry("corvus").exists()


# The terms, found inside the run ---------------------------------------------------------------------------------

NO_TERMS = "2 entries have no term in i18n/terms/tr.yaml yet"


def test_an_entry_with_no_term_blocks_its_draft_and_asks_the_finder(tmp_path, monkeypatch):
    """The book has no terms file for the language. No hand step finds terms: the run asks its finder for the
    key of each entry, and until every key is there no entry is drafted, translated or finished."""
    book = Book(tmp_path, monkeypatch, forms=None)
    rounds = book.rounds("cloudflare", "tr", agents={**AGENTS, "glossary-name-finder": idle})
    final = rounds.go()
    message, context = asked(rounds)["find-entry-terms-tr"]
    assert message == "the terms of tr lack 2 things"
    assert context["lacks"] == ["corvus: no key in i18n/terms/tr.yaml", "quinquereme: no key in i18n/terms/tr.yaml"]
    assert context["task"] == "find-entry-terms" and context["terms"] == "i18n/terms/tr.yaml"
    assert context["terms_instructions"].endswith("glossary-terms.md") and "guide" not in context
    for name in ("translate-entries-cloudflare-tr", "finish-entries-claude-tr"):
        assert rounds.last[name][:2] == ("BLOCKED", NO_TERMS), name
    # the pages were drafted, and no entry: nothing is stamped while the glossary waits
    assert len(book.calls) == 3 and not book.entry("corvus").exists() and final["stamp-tr"] == "BLOCKED"
    assert "glossary-translator-tr" not in rounds.started and book.stamps(book.folder) is None

    # with a finder that finds one term and not the other: one entry is translated, the other is held back
    book.found = {"corvus": FORMS["corvus"]}
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert rounds.started[0] == "glossary-name-finder-tr" and rounds.started.count("glossary-name-finder-tr") == 1
    assert book.glossary().forms("tr") == {"corvus": FORMS["corvus"], "quinquereme": UNSOURCED}
    assert len(book.calls) == 4 and book.entry("corvus").exists() and not book.entry("quinquereme").exists()
    assert set(book.stamps(book.entries / "corvus")) == {"text"} and book.stamps(book.entries / "quinquereme") == {}
    # a second run asks the finder for nothing: every key is there
    again = book.rounds("cloudflare", "tr")
    assert set(again.go().values()) <= DONE and again.started == []


def test_with_an_agent_as_the_source_the_finder_waits_for_no_budget(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch, forms=None)
    # while the terms are not found, the glossary's translator is not asked: an entry's title is its term
    rounds = book.rounds("claude", "tr", agents={**AGENTS, "glossary-name-finder": idle})
    rounds.go()
    assert rounds.last["translate-entries-claude-tr"][:2] == ("BLOCKED", NO_TERMS)
    assert "glossary-translator-tr" not in rounds.started and book.page("mylae", "tr").exists()
    rounds = book.rounds("claude", "tr", agents={**AGENTS, "glossary-translator": idle})
    rounds.go()
    assert rounds.last["translate-entries-claude-tr"][0] == "ACTION REQUIRED", "the terms are there, the work is asked"
    assert "glossary-name-finder-tr" in rounds.started and book.figures == 0 and book.calls == []
    rounds = book.rounds("claude", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert "korvus" in (book.entries / "corvus" / "i18n" / "tr.yaml").read_text()


def test_with_a_model_the_finder_is_not_started_on_a_day_the_draft_cannot_follow(tmp_path, monkeypatch):
    """The finder is an agent with either source, and it is paid. With a model it is held where the model could
    not write the entries it frees: before the day's figure is read, after a stop, and where the day has no
    room for the first of them."""
    book = Book(tmp_path, monkeypatch, forms=None)
    # before the day's figure is read: the run is stopped for want of a count, and the finder with it
    rounds = book.rounds("cloudflare", "tr")
    rounds.check()
    status, message, context = rounds.last["find-entry-terms-tr"]
    assert status == "BLOCKED" and "no count for today" in f"{message} {(context or {}).get('why')}"
    # the day ends after one page: a stop, and nothing starts
    book.room_for("tr", 1)
    monkeypatch.setitem(draft.run.__kwdefaults__, "workers", 1)
    final = rounds.go()
    assert len(book.calls) == 1 and rounds.started == [] and "used up" in rounds.said
    assert rounds.last["find-entry-terms-tr"][0] == "BLOCKED" and asked(rounds) == {}

    # The next day has room for the two pages that are left and for no entry. The pages are no longer what
    # stops the run, and the finder is still held: the entries it would free do not fit the day.
    book.clock += DAY
    pages, entries = book.units()
    most = [constraints.most(pages, text, "tr", doors.blocks) for text in pages.missing("tr")]
    book.used = 10000 - sum(most) - 0.5
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert len(book.calls) == 3 and rounds.started == [], "no agent is paid on a day the model cannot go on"
    status, message, context = rounds.last["find-entry-terms-tr"]
    assert status == "BLOCKED" and "today's neuron budget is used up" in f"{message} {(context or {}).get('why')}"
    assert rounds.said.startswith(constraints.STOPPED) and "2 texts that an agent's work frees" in rounds.said
    assert entries.terms_lacking("tr") == ["corvus", "quinquereme"] and final["stamp-tr"] == "BLOCKED"

    # A day with room for one entry of the two. The finder is paid once for both terms, so it is held until
    # the day can take every entry it frees: a finder that started here would leave one entry with no draft.
    book.clock += DAY
    one, other = (constraints.most(entries, text, "tr", doors.blocks) for text in entries.texts())
    book.used = 10000 - max(one, other) - 0.5
    rounds = book.rounds("cloudflare", "tr")
    rounds.go()
    assert len(book.calls) == 3 and rounds.started == [], "room for one entry of two starts no finder"
    assert "2 texts that an agent's work frees" in rounds.said
    # ... and on a day with room for both, to the last neuron, it starts
    book.clock += DAY
    book.used = 10000 - one - other - 0.5
    rounds = book.rounds("cloudflare", "tr", agents={**AGENTS, "glossary-name-finder": idle})
    rounds.go()
    assert rounds.started == ["glossary-name-finder-tr"] and len(book.calls) == 3

    # a day with room: the finder starts, the entries follow, and the language is stamped
    book.clock += DAY
    book.used = 0
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert "glossary-name-finder-tr" in rounds.started and len(book.calls) == 5


def test_a_later_language_waits_while_the_terms_of_an_earlier_one_are_looked_for(tmp_path, monkeypatch):
    """Two languages. The pages of the first are drafted and its finder of terms is at work: its entries are
    held back, so no text of them is "left" for the model. They are still the first language's, and the second
    language starts nothing until they are drafted: no name is looked for, no page is drafted, and its own
    finder is not paid."""
    book = Book(tmp_path, monkeypatch, forms=None)
    rounds = book.rounds("cloudflare", "tr", "de", agents={**AGENTS, "glossary-name-finder": idle})
    final = rounds.go()
    assert rounds.started == ["glossary-name-finder-tr"]
    assert len(book.calls) == 3 and not list(book.root.rglob("text/de.md")), "no text of de while tr waits"
    assert rounds.last["find-entry-terms-de"][:2] == ("BLOCKED", "tr is drafted first")
    pages = next(task for task in rounds.workflow.tasks if label(task) == "translate-pages-cloudflare-de")
    assert final["translate-pages-cloudflare-de"] == "FAILED" and rounds.held(pages)
    assert rounds.said is None, "the run is not stopped: the day has room for the entries of tr"
    # the finder ends: tr is drafted whole, and then de follows, its own finder too
    rounds = book.rounds("cloudflare", "tr", "de")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert rounds.started.index("glossary-name-finder-tr") < rounds.started.index("glossary-name-finder-de")
    assert len(book.calls) == 10 and book.entry("corvus", "de").exists()
    assert rounds.ran.index("translate-entries-cloudflare-tr") < rounds.ran.index("translate-pages-cloudflare-de")


def test_a_terms_file_that_cannot_be_read_asks_its_finder_and_ends_no_task_in_error(tmp_path, monkeypatch):
    """The finder is the one agent that can mend its own file. So a file that does not parse is a line of its
    task's `lacks`, with either source: no task ends as ERROR, no entry is written, and nothing is stamped."""
    for source in ("cloudflare", "claude"):
        book = Book(tmp_path / source, monkeypatch)
        (book.root / "i18n" / "terms" / "tr.yaml").write_text('corvus: {name: "the "korvus""}\n')
        rounds = book.rounds(source, "tr", agents={**AGENTS, "glossary-name-finder": idle})
        final = rounds.go()
        assert "ERROR" not in final.values(), final
        message, context = asked(rounds)["find-entry-terms-tr"]
        assert message == "the terms of tr lack 1 things" and len(context["lacks"]) == 1
        assert context["lacks"][0].startswith("i18n/terms/tr.yaml cannot be read as a mapping")
        assert context["lacks"][0].endswith("mend the file, and keep each term it holds")
        assert not book.entry("corvus").exists() and final["stamp-tr"] == "BLOCKED"
        assert "glossary-translator-tr" not in rounds.started
        # the finder mends it, and the run goes on to its stamp
        rounds = book.rounds(source, "tr")
        final = rounds.go()
        assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                             if status not in DONE}
        assert rounds.started[0] == "glossary-name-finder-tr" and book.entry("corvus").exists()


def test_the_days_figure_is_read_for_a_run_whose_one_work_is_a_term_nobody_looked_for(tmp_path, monkeypatch):
    """The pages have their stamps and every entry was held back. Then a term is to be looked for again. The
    model has no text left today, and will have one once the term is found: so the day's figure is read, and
    the finder, which waits for it, is not held for good."""
    book = Book(tmp_path, monkeypatch, forms={id: UNSOURCED for id in ENTRIES})
    assert set(book.rounds("cloudflare", "tr").go().values()) <= DONE
    book.forms("tr", None)
    book.clock += DAY
    figures, calls = book.figures, len(book.calls)
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert book.figures > figures and "read-budget" in rounds.ran
    assert rounds.started == ["glossary-name-finder-tr", "glossary-translator-tr", "glossary-translation-reviewer-tr"]
    assert len(book.calls) == calls + 2 and set(book.stamps(book.entries / "corvus")) == {"text"}


def test_the_finders_check_counts_keys_statuses_and_sources(tmp_path, monkeypatch):
    one = sources("korvus")[:1]
    book = Book(tmp_path, monkeypatch, forms={
        "corvus": {"name": "korvus", "status": "sourced", "sources": one},
        "quinquereme": {"name": "beşli", "status": "found"}, "another-storys": {"status": "nonsense"}})
    unit = book.glossary()
    assert unit.terms_lacking("tr") == []
    few = "corvus: status sourced takes 2 sources, each a file of its own, it has 1"
    assert unit.term_faults("tr") == [
        few, "quinquereme: its status in i18n/terms/tr.yaml is one of sourced, single, unsourced, not found"]
    # a term with a fault is not done, also where all else has its stamp: its finder is asked
    assert not unit.settled("tr")
    book.forms("tr", {"corvus": {"status": "single", "sources": one}, "quinquereme": UNSOURCED})
    assert unit.term_faults("tr") == ["corvus: status single takes a name"]
    finder = next(task for task in book.load("claude", "tr").tasks if task.get_name() == "find-entry-terms")
    with pytest.raises(Exception, match="the terms of tr lack 1 things") as said:
        finder.check()
    assert said.value.context["lacks"] == ["corvus: status single takes a name"]

    def faults(**term):
        book.forms("tr", {"corvus": {"name": "korvus", "status": "sourced", **term}, "quinquereme": UNSOURCED})
        return unit.term_faults("tr")

    assert faults(sources=sources("korvus")) == []
    # the same source twice is one source, and so are two quotes of one file
    assert faults(sources=one * 2) == [few]
    assert faults(sources=[*one, {"file": one[0]["file"], "quote": "Bir korvus daha."}]) == [few]
    # a source is a file and a quote: anything else is counted as none, and said
    shape = "corvus: each of its sources is a file and a quote"
    none = "corvus: status sourced takes 2 sources, each a file of its own, it has 0"
    assert faults(sources=[1, 2]) == [shape, none]
    assert faults(sources="a book") == [shape, none]
    assert faults(sources=[*one, {"file": "sources/b.txt"}]) == [shape, few]
    # the term stands in each of its quotes as it is written, or a form the finder names does
    other = {"file": "sources/b.txt", "quote": "Romalılar köprüyü indirdi."}
    assert faults(sources=[*one, other]) == [
        'corvus: "korvus" is not in its quote of sources/b.txt: write the form the quote has under forms']
    assert faults(sources=[*one, other], forms=["köprüyü"]) == []
    assert faults(sources=[*one, other], forms="köprüyü") != [], "forms is a list"


def fails_the_term_once(failed):
    """A reviewer that reads the quotes of `corvus`, finds them of another thing, and fails the finder for it.
    Its second round passes the work as it stands."""
    def review(book, tasks):
        for task in tasks:
            finder = next(seen for seen in task.reviewed_tasks if seen.get_name() == "find-entry-terms")
            says = {} if failed else {finder.identity_key: [{"says": "corvus: both quotes are of a raven"}]}
            failed.append(task.get_name())
            task.write_review(says, task.get_fingerprints())
    return review


def finds_another_term(book, tasks):
    """A finder that fills the keys that lack, and, asked again, puts the term of `corvus` right."""
    if book.glossary().terms_lacking(tasks[0].lang):
        return AGENTS["glossary-name-finder"](book, tasks)
    book.forms("tr", {**FORMS, "corvus": {"name": "kargalı köprü", "status": "sourced",
                                          "sources": sources("kargalı köprü")}})


@pytest.mark.parametrize("source", ["cloudflare", "claude"])
def test_a_term_the_reviewer_fails_goes_back_to_its_finder_and_the_title_follows(tmp_path, monkeypatch, source):
    """The finder is a producer of the glossary's review. A failure for it starts it again, also where a model
    wrote the texts: it costs no call. Once the term is put right, the title that holds the old one is asked
    for again, of the glossary's translator, and the review reads the entry once more before any stamp."""
    book, failed = Book(tmp_path, monkeypatch, forms=None), []
    rounds = book.rounds(source, "tr", agents={**AGENTS, "glossary-name-finder": finds_another_term,
                                               "glossary-translation-reviewer": fails_the_term_once(failed)})
    title = book.entries / "corvus" / "i18n" / "tr.yaml"
    while not failed:
        rounds.round()
    assert "korvus" in title.read_text() and book.stamps(book.folder) is None
    rounds.check()
    assert asked(rounds)["find-entry-terms-tr"][0] == "the reviews have failures"
    calls = len(book.calls)
    # the finder alone: the title still holds the old term, and its task asks for it
    assert rounds.round() == ["glossary-name-finder-tr"]
    rounds.check()
    finish = "finish-entries-claude-tr" if source == "cloudflare" else "translate-entries-claude-tr"
    message, context = asked(rounds)[finish]
    assert context["lacks"] == [
        'content/shared/glossary/corvus/i18n/tr.yaml: entry.title is "korvus", and the term of '
        'i18n/terms/tr.yaml is "kargalı köprü": write the term as the title, and in the entry\'s text']
    assert rounds.status("stamp-tr") == "BLOCKED" and not any("--stamp" in line for line in book.commands())
    # The reviewer asks in the words of its first ask. A launcher starts an agent for the same ask a second
    # time; these rounds do not, so the first ask is taken out of their memory.
    rounds.asked.pop("glossary-translation-reviewer-tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    assert "kargalı köprü" in title.read_text() and len(failed) == 2
    assert rounds.started.count("glossary-name-finder-tr") == 2
    assert rounds.started.count("glossary-translator-tr") == 2
    assert len(book.calls) == calls, "a term that is put right sends no text to a model again"


def test_a_term_that_changes_after_its_review_is_reviewed_again(tmp_path, monkeypatch):
    """The finder is one more producer of the glossary's review: the reviewer reads each term's sources."""
    book = Book(tmp_path, monkeypatch, forms=None)
    rounds = book.rounds("cloudflare", "tr")
    while "glossary-translation-reviewer-tr" not in rounds.started:
        rounds.round()
    rounds.check()
    assert rounds.status("review-entries-translation-tr") == "COMPLETED"
    reviewer = next(task for task in rounds.workflow.tasks if task.get_name() == "review-entries-translation")
    assert "find-entry-terms" in {task.get_name() for task in reviewer.reviewed_tasks}
    # a second source is put in the place of the first: the term and its title stand, the review does not
    again = [sources("korvus")[1], {"file": "sources/c.txt", "quote": "Bir korvus."}]
    book.forms("tr", {**FORMS, "corvus": {**FORMS["corvus"], "sources": again}})
    rounds.check()
    assert rounds.status("review-entries-translation-tr") == "ACTION REQUIRED"


def test_a_fault_in_a_stamped_page_is_asked_of_the_glossarys_reviewer(tmp_path, monkeypatch):
    """A story translated first and given its terms later: its pages have their stamps, so their reviewer reads
    nothing. The glossary's translator writes into a page, and here loses a link of it. The stamp holds that
    fault, and the reviewer that still works is asked for it: a fault asked of nobody ends the run for good."""
    def loses_a_link(book, tasks):
        AGENTS["glossary-translator"](book, tasks)
        page = book.page("mylae", "tr")
        page.write_text(page.read_text().replace("[Lipara](@lipara)", "Lipara"))

    book = Book(tmp_path, monkeypatch, forms={id: UNSOURCED for id in ENTRIES})
    assert set(book.rounds("cloudflare", "tr").go().values()) <= DONE
    book.forms("tr", FORMS)
    rounds = book.rounds("cloudflare", "tr", agents={**AGENTS, "glossary-translator": loses_a_link})
    final = rounds.go()
    assert final["stamp-tr"] == "BLOCKED" and rounds.last["stamp-tr"][1] == "1 link faults in the texts of tr"
    assert list(asked(rounds)) == ["review-entries-translation-tr"]
    message, context = asked(rounds)["review-entries-translation-tr"]
    assert message == "1 link faults in the texts of tr" and "010-mylae/text/tr.md" in context["lacks"][0]
    # the same for a problem kitap names in such a page
    reviewer = next(task for task in rounds.workflow.tasks if task.get_name() == "review-entries-translation")
    page = {"where": "pages/010-sea/010-mylae", "kind": "paragraphs", "line": "2 for 1"}
    assert constraints.owned(reviewer, [page]) == [page]
    pages = next(task for task in rounds.workflow.tasks if task.get_name() == "review-translation")
    assert [type(unit).__name__ for unit in pages.answers_for()] == ["StoryPages"]


def test_a_binding_written_after_kitaps_check_is_not_stamped_unread(tmp_path, monkeypatch):
    """kitap's check answered for the work as it stood. A binding written after it is seen by no stamp, since a
    stamp reads a text without its bindings: so the key of the kept answer holds the bindings too, and the
    review of the glossary opens again."""
    book = Book(tmp_path, monkeypatch)
    rounds = book.rounds("cloudflare", "tr")
    while "check-translation-tr" not in rounds.ran:
        rounds.round()
    stamp = next(task for task in rounds.workflow.tasks if task.get_name() == "stamp")
    key = constraints.work_key(stamp)["fingerprint"]
    assert constraints.kept_problems(stamp) == [] and not any("--stamp" in line for line in book.commands())
    book.page("land", "tr").write_text("The [army](#corvus) marched.\n")
    assert constraints.work_key(stamp)["fingerprint"] != key and constraints.kept_problems(stamp) is None
    final = rounds.go()
    assert final["stamp-tr"] == "BLOCKED" and book.stamps(book.folder) is None
    assert not any("--stamp" in line for line in book.commands())
    assert list(asked(rounds)) == ["review-entries-translation-tr"]


def test_a_binding_that_changes_after_its_review_is_reviewed_again(tmp_path, monkeypatch):
    """With a model as the source. Which word carries a binding is a choice of meaning, and no stamp sees it:
    the review of the glossary stands for the bindings it read."""
    book = Book(tmp_path, monkeypatch)
    rounds = book.rounds("cloudflare", "tr")
    while not {"glossary-translation-reviewer-tr", "translation-reviewer-tr"} <= set(rounds.started):
        rounds.round()
    rounds.check()
    assert rounds.status("review-entries-translation-tr") == rounds.status("review-translation-tr") == "COMPLETED"
    page = book.page("mylae", "tr")
    assert "[corvus](#corvus), a bridge" in page.read_text()
    page.write_text(page.read_text().replace("[corvus](#corvus), a bridge", "corvus, a [bridge](#corvus)"))
    rounds.check()
    assert rounds.status("review-entries-translation-tr") == "ACTION REQUIRED"
    assert rounds.status("review-translation-tr") == "COMPLETED", "the pages' texts are what their review read"


def test_a_glossary_that_is_not_made_is_refused_before_any_call(tmp_path, monkeypatch):
    """A term with no English entry, or a list that cannot be read, is known at the start. A run that met it
    after the pages would have paid for the pages and then stood still."""
    def no_entry(book):
        (book.entries / "corvus" / "text" / "en.md").unlink()

    def no_list(book):
        (book.folder / ".plan" / "glossary" / "terms.yaml").write_text("- [\n")

    for number, (fault, line) in enumerate((
            (no_entry, "1 entries of the story's glossary have no English text yet, the first is corvus: the glossary is "
                       "made first"),
            (no_list, f"content/{STORY}/.plan/glossary/terms.yaml cannot be read as a list of terms"))):
        for source in ("cloudflare", "claude"):
            book = Book(tmp_path / str(number) / source, monkeypatch)
            fault(book)
            rounds = book.rounds(source, "tr")
            final = rounds.go()
            assert rounds.started == [] and rounds.ran == [] and book.calls == [] and book.figures == 0
            assert set(final.values()) <= {"BLOCKED", "SKIPPED"} and rounds.last["stamp-tr"][1] == line


def a_second_story(tmp_path, monkeypatch, listed="en"):
    """The first story is translated and stamped, its two entries with it. A second story binds one of them."""
    book = Book(tmp_path, monkeypatch)
    assert set(book.rounds("cloudflare", "tr").go().values()) <= DONE
    book.second_story(listed)
    unit = book.glossary()
    assert unit.settled("tr") and unit.worked("tr") == ["corvus"], "the entry is settled for the second story too"
    return book


def test_a_second_story_binds_the_word_of_an_entry_that_has_its_stamp(tmp_path, monkeypatch):
    """The entry was translated, reviewed and stamped in the first story's run. For the second story it is
    sent to no model again, and its word is still bound in the second story's page, by the glossary's
    translator, and read by the glossary's reviewer."""
    book = a_second_story(tmp_path, monkeypatch)
    calls = len(book.calls)
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert set(final.values()) <= DONE, {name: rounds.last[name] for name, status in final.items()
                                         if status not in DONE}
    # The two pages are sent side by side, so the order of the two calls is nobody's to say. What is held is
    # the set: each page once, and no entry again.
    assert sorted(book.calls[calls:]) == ["A corvus on each ship.", "A storm."], "the two pages, and no entry"
    assert sorted(rounds.started) == ["glossary-translation-reviewer-tr", "glossary-translator-tr",
                                      "translation-reviewer-tr", "translator-tr"]
    assert book.page("fleet", "tr").read_text() == "A [corvus](#corvus) on each ship.\n"
    assert set(book.stamps(book.folder)) == {"fleet", "storm"} and set(book.stamps(book.entries / "corvus")) == {"text"}


def test_with_a_model_the_entries_are_finished_once_the_page_that_binds_stands(tmp_path, monkeypatch):
    """The second story shows the language already, and its entry has its stamp: nothing else holds the
    glossary's translator back. It waits for the text of the page that takes the binding."""
    book = a_second_story(tmp_path, monkeypatch, listed="en, tr")
    rounds = book.rounds("cloudflare", "tr")
    rounds.check()
    assert rounds.last["finish-entries-claude-tr"][:2] == (
        "BLOCKED", "1 pages that bind a word have no text in tr yet")
    assert asked(rounds) == {}


def test_the_stop_holds_the_glossarys_agents_by_the_gates_alone(tmp_path, monkeypatch):
    """The second story's entry is settled, and its pages are not: the day ends after the first of them. The
    gate of the stop asks each task whether its work is done, and the work on a glossary is done when the run
    is: so the binding is asked of nobody, also with no launcher that asks before it starts an agent."""
    book = a_second_story(tmp_path, monkeypatch, listed="en, tr")
    # one text at a time, so the page that binds is the one that is written
    monkeypatch.setitem(draft.run.__kwdefaults__, "workers", 1)
    # five minutes on, the day's figure is read again
    book.clock += 600
    pages = book.units()[0]
    book.used = 10000 - constraints.most(pages, pages.texts()[0], "tr", doors.blocks) - 0.5
    rounds = book.rounds("cloudflare", "tr")
    final = rounds.go()
    assert book.page("fleet", "tr").exists() and not book.page("storm", "tr").exists()
    assert rounds.started == [] and "used up" in rounds.said
    for name in ("finish-entries-claude-tr", "translate-strings-claude-tr", "review-entries-translation-tr"):
        assert final[name] == "BLOCKED", (name, rounds.last[name])
    assert rounds.last["finish-entries-claude-tr"][1] == constraints.STOPPED
    assert asked(rounds) == {}


def test_each_signal_of_the_glossary_names_what_its_agent_reads(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    (book.root / "agents").mkdir()
    (book.root / "agents" / "glossary-translation.md").write_text("# This book's rules\n")
    tasks = {task.get_name(): task for task in book.load("cloudflare", "tr").tasks}
    finish = tasks["finish-entries-claude"].agent_context()
    assert finish["task"] == "finish-entries-claude" and finish["language"] == "tr"
    assert finish["instructions"] == str((NOTES / "glossary-translation.md").resolve())
    assert finish["rules"] == str((NOTES / "glossary.md").resolve())
    assert finish["guide"] == "node_modules/@openbooknetwork/kitap/agents/translator.md"
    assert finish["book_rules"] == "agents/glossary-translation.md"
    assert finish["list"] == f"content/{STORY}/.plan/glossary/terms.yaml"
    assert finish["terms"] == "i18n/terms/tr.yaml" and finish["entries"] == "content/shared/glossary"
    assert finish["unbound"] == f"content/{STORY}/.plan/glossary/unbound.yaml" and "held_back" not in finish
    review = tasks["review-entries-translation"].agent_context()
    assert review["task"] == "review-entries-translation"
    assert review["guide"].endswith("translation-reviewer.md") and review["model_drafts"].endswith("review.md")
    whole = {task.get_name(): task for task in book.load("claude", "tr").tasks}["translate-entries-claude"]
    assert whole.agent_context()["task"] == "translate-entries-claude"
    assert Cutter.stamps("The [corvus](#corvus).") == Cutter.stamps("The corvus.")


def test_the_notes_tell_the_reviewer_to_read_each_term_and_who_may_change_the_terms_file():
    """The code lets a reviewer fail the finder. It is the notes that make a reviewer read a term at all: so
    what they say of it is held here, word for word where a word decides."""
    def one_line(text):
        return " ".join(text.split())

    notes = one_line((NOTES / "glossary-translation.md").read_text())
    review = notes[notes.index("## The review"):]
    for words in ("the finder of the terms is one of the producers you review, with either source of the texts",
                  "Open each of its `sources` and read the quote in its file",
                  "is a failure for `find-entry-terms`",
                  "A term marked `unsourced`", "Read what the finder tried",
                  "You never write into the terms file",
                  "A failure for the finder costs no call to a model, also where a model wrote the texts"):
        assert words in review, words
    yours = notes[notes.index("## What is yours"):notes.index("## The title")]
    assert "The terms file, `i18n/terms/<lang>.yaml`, is the finder's alone" in yours
    title = notes[notes.index("## The title"):notes.index("## The binding")]
    assert "The title is the term letter for letter" in title
    assert "put it in the place of the old one in the entry's text, whoever wrote that text" in title
    finder = one_line((NOTES / "glossary-terms.md").read_text())
    for words in ("A failure of the reviewer", "the reviews have failures", "A file that cannot be read",
                  "never write the file anew", "Two sources are two files", "write that form under `forms`"):
        assert words in finder, words
    role = one_line((NOTES.parents[1] / "book" / ".claude" / "agents" / "glossary-translation-reviewer.md").read_text())
    assert "fail `find-entry-terms` for a term that is wrong" in role and "never write into the terms file" in role


def test_the_command_lists_what_a_run_would_hold_back(tmp_path, monkeypatch):
    from sozluk.__main__ import held
    book = Book(tmp_path, monkeypatch, forms={"corvus": FORMS["corvus"]})
    said = []
    held(STORY, ["tr", "de"], root=book.root, out=said.append)
    assert said == ["tr: 1 of 2 entries are held back", "  quinquereme: it has no term in i18n/terms/tr.yaml",
                    "de: 2 of 2 entries are held back", "  corvus: i18n/terms/de.yaml is not written",
                    "  quinquereme: i18n/terms/de.yaml is not written"]

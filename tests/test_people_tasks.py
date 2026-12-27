"""The people of a glossary as tasks of a book's workflow: which agents a run starts, in which order, what each
gate waits for, and that a second run starts none."""

import pytest
import yaml

from people import AGENTS, DONE, OF_TERMS, PEOPLE, Book
from sozluk import AGENTS as SHARED
from sozluk import glossary
from sozluk.glossary import Terms


def test_a_story_gets_its_people_with_no_list_of_terms(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    run = book.rounds("people")
    statuses = run.go()
    assert {statuses[name] for name in PEOPLE} <= DONE, statuses
    assert {statuses[name] for name in OF_TERMS} == {"SKIPPED"}, "the terms are no part of this run"
    assert not Terms(book.folder).file.exists(), "no agent of the terms made a list nobody asked for"
    # each producer before its reviewer, and the reviewer of the list and of the names before the writer
    assert run.started == ["people-picker", "people-reviewer", "people-namer", "people-name-reviewer",
                           "people-writer", "people-image-finder", "people-reviewer"]
    assert "[Selim](#selim-i)" in book.page("court").read_text()
    assert glossary.names(book.folder) == {"selim-i-portrait": "none", "sehzade-bayezid-portrait": "none"}


def test_a_second_run_starts_no_agent_and_asks_nothing_of_the_work_the_first_made(tmp_path, monkeypatch):
    """Every check is true before the writer and after it: the names, whose `entry: new` now has a folder with
    the same identifier and a placed portrait, and the picker's list, whose word now stands inside a link."""
    book = Book(tmp_path, monkeypatch)
    book.rounds("people").go()
    again = book.rounds("people")
    statuses = again.go()
    assert again.started == [] and again.ran == []
    assert {statuses[name] for name in PEOPLE} <= DONE
    assert book.names().lacks() == [] and book.names().people.lacks() == [] and book.people_entries().lacks() == []


def test_a_story_gets_its_terms_with_no_people(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    run = book.rounds("terms")
    statuses = run.go()
    assert {statuses[name] for name in PEOPLE} == {"SKIPPED"}
    assert {statuses[name] for name in OF_TERMS} == {"COMPLETED"}
    assert not any(agent.startswith("people") for agent in run.started)
    assert not book.names().people.file.exists()


def test_a_run_of_both_makes_the_terms_first_and_two_agents_never_write_one_page(tmp_path, monkeypatch):
    """The people's writer is held until the terms' review passed and their images are placed, whatever stands
    on the disk before: with no list of terms yet, nothing waits in any file, and the gate still holds."""
    book = Book(tmp_path, monkeypatch)
    run = book.rounds("terms", "people")
    seen = []

    def writer(book_, tasks):
        seen.append(dict(run.check()))
        AGENTS["people-writer"](book_, tasks)

    run.agents = {**AGENTS, "people-writer": writer}
    for _ in range(3):
        run.round()
    assert "people-writer" not in run.started and "glossary-writer" in run.started
    assert run.status("write-people") == "BLOCKED"
    statuses = run.go()
    assert set(statuses.values()) <= DONE
    assert seen[0]["place-entry-images"] == "COMPLETED" and seen[0]["review-entries"] == "COMPLETED"
    text = book.page("war").read_text()
    assert "[corvus](#corvus)" in text and "[Selim](#selim-i)" in book.page("court").read_text()
    again = book.rounds("terms", "people")
    again.go()
    assert again.started == []


def test_the_people_wait_for_terms_that_are_not_finished_also_where_the_run_makes_people_alone(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    Terms(book.folder).file.write_text(yaml.safe_dump(book.terms))
    run = book.rounds("people")
    run.go()
    assert run.status("write-people") == "BLOCKED"
    assert "the glossary of the story's terms is finished first" in run.message("write-people")
    assert "people-writer" not in run.started
    book.rounds("terms").go()
    run = book.rounds("people")
    assert run.go()["write-people"] == "COMPLETED"


def test_each_task_waits_for_the_review_before_it(tmp_path, monkeypatch):
    """A dependency holds back a run alone, so each order is a gate on the reviews as they stand."""
    book = Book(tmp_path, monkeypatch)
    quiet = {**AGENTS, "people-reviewer": lambda *_: None, "people-name-reviewer": lambda *_: None}
    run = book.rounds("people", agents=quiet)
    run.go()
    assert run.status("name-people") == "BLOCKED"
    assert run.message("name-people") == "waits for the review of the list of people to pass"
    assert "people-namer" not in run.started
    run = book.rounds("people", agents={**quiet, "people-reviewer": AGENTS["people-reviewer"]})
    run.go()
    assert "people-namer" in run.started and "people-writer" not in run.started
    assert run.status("write-people") == "BLOCKED" and "waits for the review of the names" in run.message("write-people")
    # the names passed: the entries are written, and their images are placed only after their own review
    seen = []
    late = {**AGENTS, "people-reviewer": lambda book_, tasks: seen.append(run.status("place-person-images"))
            or AGENTS["people-reviewer"](book_, tasks)}
    run = book.rounds("people", agents=late)
    assert run.go()["place-person-images"] == "COMPLETED"
    assert seen == ["BLOCKED"]


def test_a_failed_name_goes_back_to_the_namer_before_anything_is_written(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    failed = []

    def name_reviewer(book_, tasks):
        task = tasks[0]
        prints = task.get_fingerprints()
        if not failed:
            failed.append(True)
            task.write_review({key: [{"name": "Selim", "says": "Q1 is another Selim"}] for key in prints}, prints)
            book.found["Selim"] = ("selim-i", "Selim I", "Q11")
        else:
            task.write_review({}, prints)

    run = book.rounds("people", agents={**AGENTS, "people-name-reviewer": name_reviewer})
    assert run.go()["write-people"] == "COMPLETED"
    assert run.started.count("people-namer") == 2
    assert run.started.index("people-writer") > len(run.started) - 1 - run.started[::-1].index("people-namer")
    assert yaml.safe_load((book.entries / "selim-i" / "entry.yaml").read_text())["wikidata"] == "Q11"


def test_each_signal_of_the_people_names_the_peoples_rules_and_never_the_terms(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    (book.root / "agents").mkdir()
    (book.root / "agents" / "glossary.md").write_text("# A person gets no entry\n")
    (book.root / "agents" / "people.md").write_text("# The people\n")
    run = book.rounds("terms", "people")
    files = {"pick-people": "pick_people.md", "review-people-list": "review_people_list.md",
             "name-people": "name_people.md", "review-people-names": "review_people_names.md",
             "write-people": "write_people.md", "find-person-images": "find_person_images.md",
             "review-people": "review_people.md"}
    for name, file in files.items():
        context = run.task(name).agent_context()
        assert context["instructions"] == str((SHARED / file).resolve()) and (SHARED / file).is_file()
        assert context["rules"] == str((SHARED / "people.md").resolve()), name
        assert context["book_rules"] == "agents/people.md"
        assert "glossary.md" not in str(context)
        assert context["list"] == "content/a-story/.plan/glossary/people.yaml"
        assert context["names"] == "content/a-story/.plan/glossary/people-names.yaml"
    assert run.task("pick-people").agent_context()["most_on_a_page"] == 2
    assert run.task("write-entries").agent_context()["rules"].endswith("glossary.md")
    assert run.task("write-entries").agent_context()["book_rules"] == "agents/glossary.md"


def test_a_story_that_rests_on_nobody_costs_one_picker_and_one_review_of_the_list(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    book.picks = []
    run = book.rounds("people")
    statuses = run.go()
    assert run.started == ["people-picker", "people-reviewer"]
    assert {statuses[name] for name in PEOPLE} <= DONE
    assert not book.names().file.exists()


def test_a_story_with_no_term_costs_one_picker(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    book.terms = []
    run = book.rounds("terms", "people")
    statuses = run.go()
    assert [agent for agent in run.started if agent.startswith("glossary")] == ["glossary-picker"]
    assert set(statuses.values()) <= DONE, "and the people are not held by terms that are none"


# A person shared across stories (7.2) ------------------------------------------------------------------------------

def second_story(book):
    """A second story that tells of Selim under another name, and of another man who is called Bayezid too."""
    book.add_story("b-story", {"010-egypt": "Yavuz marches on Cairo. Bayezid the vizier stays.\n",
                               "020-home": "Yavuz comes home. Bayezid the vizier greets him.\n"})
    book.story = "b-story"
    book.picks = [{"name": "Yavuz", "who": "Ottoman sultan from 1512", "why": "his campaign", "page": "egypt",
                   "word": "Yavuz", "earlier": [], "later": {"page": "home", "word": "Yavuz"}},
                  {"name": "Bayezid", "who": "a vizier", "why": "he holds the capital", "page": "egypt",
                   "word": "Bayezid", "earlier": [], "later": {"page": "home", "word": "Bayezid"}}]
    book.found = {"Yavuz": ("selim-i", "Selim I", "Q1"), "Bayezid": ("bayezid-pasha", "Bayezid Pasha", "Q8")}
    book.made = set()


def test_a_second_story_binds_the_entry_the_first_made_and_changes_nothing_of_it(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    book.images = {"selim-i-portrait": "none"}
    book.rounds("people").go()
    text = (book.entries / "selim-i" / "text" / "en.md").read_text()
    placed = glossary.names_file(book.folder).read_text()
    second_story(book)
    book.source("Selim I was sultan. Bayezid Pasha was a vizier.\n")

    def namer(book_, tasks):
        AGENTS["people-namer"](book_, tasks)
        lines = yaml.safe_load(book.names().file.read_text())
        lines[1]["not_same"] = [{"id": "sehzade-bayezid", "why": "that is the prince; this is the vizier"}]
        book.names().file.write_text(yaml.safe_dump(lines, allow_unicode=True))

    run = book.rounds("people")
    run.go()
    # two people of one name: the match is a lack until the namer answers it, and no writer starts before
    assert any("the book's entry `sehzade-bayezid` is called `Bayezid` too" in line
               for line in run.context("name-people").get("lacks", []))
    assert "people-writer" not in run.started
    run = book.rounds("people", agents={**AGENTS, "people-namer": namer})
    statuses = run.go()
    assert {statuses[name] for name in PEOPLE} <= DONE
    lines = {line["name"]: line for line in book.names().read()}
    assert lines["Yavuz"]["entry"] == "existing" and lines["Bayezid"]["entry"] == "new"
    # the shared entry: its text stands, its one change is the second story's name, and its image is not asked for
    assert (book.entries / "selim-i" / "text" / "en.md").read_text() == text
    assert yaml.safe_load((book.entries / "selim-i" / "entry.yaml").read_text())["also"] == ["Selim", "Yavuz"]
    listed = yaml.safe_load((book.folder / ".plan" / "glossary" / "people-images.yaml").read_text())
    assert [entry["placeholder"] for entry in listed] == ["bayezid-pasha-portrait"]
    after = glossary.names_file(book.folder).read_text()
    assert all(line in after for line in placed.splitlines()), "no line the file held changed"
    assert "[Yavuz](#selim-i)" in book.page("egypt").read_text()
    assert sorted(folder.name for folder in book.entries.iterdir() if folder.is_dir()) == \
        ["bayezid-pasha", "sehzade-bayezid", "selim-i"]
    # and the first story still passes every check of its own
    book.story = "a-story"
    assert book.names().lacks() == [] and book.people_entries().lacks() == []


def test_a_second_folder_for_one_identifier_is_refused_before_a_writer_starts(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    book.rounds("people").go()
    second_story(book)
    book.source("Selim I was sultan. Yavuz Sultan Selim was sultan. Bayezid Pasha was a vizier.\n")
    book.found["Yavuz"] = ("yavuz-sultan-selim", "Yavuz Sultan Selim", "Q1")
    stubborn = {**AGENTS, "people-namer": lambda book_, tasks: book.names().file.write_text(yaml.safe_dump(
        [book.name_line("Yavuz"), {**book.name_line("Bayezid"), "not_same": [
            {"id": "sehzade-bayezid", "why": "the prince"}]}], allow_unicode=True))}
    run = book.rounds("people", agents=stubborn)
    run.go()
    assert run.status("name-people") == "ACTION REQUIRED"
    assert any("the book's entry `selim-i` has the identifier Q1, so it is this person" in line
               for line in run.context("name-people")["lacks"])
    assert "people-writer" not in run.started and not (book.entries / "yavuz-sultan-selim").exists()


def test_a_fresh_checkout_blocks_the_namer_on_its_sources_and_starts_nobody(tmp_path, monkeypatch):
    import shutil
    book = Book(tmp_path, monkeypatch)
    book.rounds("people").go()
    (book.folder / "names-people.urls").write_text("https://example.org/a  # a history\n")
    shutil.rmtree(book.folder / ".names-people")
    run = book.rounds("people")
    run.go()
    assert run.started == [] and run.status("name-people") == "BLOCKED"
    assert "the sources of the people's names are not in this checkout" in run.message("name-people")


def test_a_story_whose_people_all_exist_starts_no_image_finder(tmp_path, monkeypatch):
    book = Book(tmp_path, monkeypatch)
    book.rounds("people").go()
    book.add_story("b-story", {"010-one": "Selim rides. Bayezid waits.\n", "020-two": "Selim and Bayezid meet.\n"})
    book.story = "b-story"
    book.picks = [{**pick, "page": "one", "later": {"page": "two", "word": pick["word"]}} for pick in book.picks]
    book.made = set()
    book.source()
    run = book.rounds("people")
    statuses = run.go()
    assert {statuses[name] for name in PEOPLE} <= DONE, {n: run.last[n][:2] for n in PEOPLE}
    assert "people-image-finder" not in run.started
    assert "[Selim](#selim-i)" in book.page("one").read_text()


# A check that reads every language's text of an entry, as kitap's does, and fails on the mark of an earlier shape
READS_TRANSLATIONS = ("#!/bin/sh\nfor f in content/shared/glossary/*/text/*.md; do\n"
                      "  grep -q '^<!--' \"$f\" && echo \"$f has a line the check does not know\"\n"
                      "done\necho ok\n")


def translated(book, text, *languages, stamp=True):
    """The entry of Selim with a translation in each language, stamped or not."""
    home = book.entries / "selim-i"
    (home / "i18n" / "stamps").mkdir(parents=True, exist_ok=True)
    for lang in languages:
        (home / "text" / f"{lang}.md").write_text(text)
        (home / "i18n" / f"{lang}.yaml").write_text('entry.title: "Selim"\nentry.role: "padişah"\n')
        if stamp:
            (home / "i18n" / "stamps" / f"{lang}.yaml").write_text(
                "# stamps\npages:\n  text: [aa, bb]\nstrings:\n  entry.title: 7a6c2990\n  entry.role: 11111111\n")
    return home


def of_selim(book):
    home = book.entries / "selim-i"
    return {str(file.relative_to(home)): file.read_text() for file in sorted(home.rglob("*")) if file.is_file()}


def test_an_entry_of_an_earlier_shape_is_written_again_by_its_own_story(tmp_path, monkeypatch):
    """The entries that were written with the mark `<!-- life -->`, in the English and in its translations: a run of the story that made them asks the
    writer again and nobody before it, the review opens on the new text, no image is looked for again, and no
    page changes. The book's check reads every language's text, as kitap's does, and fails on the old
    translations: they are taken away before the writer's check reads it, in every language, with a copy and a
    line each, so the writer is started once and never asked for a fault in a translation. A draft that no
    stamp names goes too, with its line in the record of what a model wrote."""
    from lisan import record

    from sozluk import retire
    from sozluk.glossary import names_file
    from sozluk.people import PersonImages
    book = Book(tmp_path, monkeypatch)
    (book.root / "node_modules" / ".bin" / "kitap").write_text(READS_TRANSLATIONS)
    assert set(book.rounds("people").go()[name] for name in PEOPLE) <= DONE
    home = book.entries / "selim-i"
    old = (home / "text" / "en.md").read_text().replace("He was born", "<!-- life -->\n\nHe was born")
    assert "<!-- life -->" in old
    (home / "text" / "en.md").write_text(old)
    translated(book, old, "tr", "ja")
    # a draft of a model that nobody reviewed: a text with no stamp, and its line in the record
    translated(book, old, "de", stamp=False)
    record.add(home, "de", {"text": "text", "model": "a-model"})
    assert book.people_entries().check_lacks() != [], "the stand-in check reads the translations"
    kept = {file: file.read_text() for file in (book.page("court"), book.page("war"), names_file(book.folder),
                                                 PersonImages(book.folder).file, home / "entry.yaml")}
    asked, seen = [], []

    def rewrite(book_, tasks):
        asked.append(run.context("write-people"))
        assert retire.notes(book.folder, run.workflow.session_id).keys() == {"selim-i", "sehzade-bayezid"}, \
            "noted when the writer is asked"
        text = home / "text" / "en.md"
        text.write_text(text.read_text().replace("<!-- life -->\n\n", "").replace("He changed", "He rewrote"))
        # what the writer's task says right after the writer's work, before Winslow ran anything
        run.check()
        seen.append((run.status("write-people"), run.message("write-people")))

    run = book.rounds("people", agents={**AGENTS, "people-writer": rewrite})
    final = run.go()
    assert set(final[name] for name in PEOPLE) <= DONE, final
    assert run.started == ["people-writer", "people-reviewer"]
    assert "no comment, and it has 1: the mark `<!-- life -->` is no longer used" in str(asked[0])
    for agent in ("people-picker", "people-namer", "people-name-reviewer", "people-image-finder"):
        assert agent not in run.started
    assert run.ran == ["retire-people-translations"]
    assert seen == [("BLOCKED", "3 translations of entries that were written again are taken away first: "
                                "retire-people-translations does it")]
    for lang in ("tr", "ja", "de"):
        assert not (home / "text" / f"{lang}.md").exists()
        # the title and the role were not written again: they stay, with their stamps
        assert (home / "i18n" / f"{lang}.yaml").read_text() == 'entry.title: "Selim"\nentry.role: "padişah"\n'
    assert (home / "i18n" / "stamps" / "tr.yaml").read_text() == \
        "# stamps\npages:\nstrings:\n  entry.title: 7a6c2990\n  entry.role: 11111111\n"
    assert record.drafts(home, "de") == {}, "the draft is withdrawn from the record"
    # never without a copy, and never silently: a line for each language, which names the run that is owed
    copy = next((book.root / ".cache" / "sozluk" / "retired").iterdir())
    for lang in ("tr", "ja", "de"):
        assert (copy / f"content/shared/glossary/selim-i/text/{lang}.md").read_text() == old
    said = (copy / "retired.txt").read_text().splitlines()
    assert [line.split(":")[0] for line in said] == ["retired in de", "retired in ja", "retired in tr"]
    assert all("A run of the translation into" in line and "The copy is under .cache/sozluk/retired/" in line
               for line in said)
    # a launcher says each line once
    assert retire.unsaid(book.root, mark=False) == said == retire.unsaid(book.root) and retire.unsaid(book.root) == []
    assert {file: file.read_text() for file in kept} == kept
    assert not retire.file_of(book.folder).exists(), "the note goes once the writer's task passes"
    again = book.rounds("people")
    assert set(again.go()[name] for name in PEOPLE) <= DONE and again.started == [] and again.ran == []


def test_a_sentence_changed_by_hand_retires_nothing(tmp_path, monkeypatch):
    """The writer was not asked: a change of the English by another hand opens the review and deletes no
    translation, in no language."""
    book = Book(tmp_path, monkeypatch)
    assert set(book.rounds("people").go()[name] for name in PEOPLE) <= DONE
    home = translated(book, "çeviri", "tr", "ja")
    text = home / "text" / "en.md"
    text.write_text(text.read_text().replace("He changed its laws.", "He changed all its laws."))
    before = of_selim(book)
    run = book.rounds("people")
    final = run.go()
    assert set(final[name] for name in PEOPLE) <= DONE, final
    assert run.started == ["people-reviewer"] and run.ran == []
    assert of_selim(book) == before and not (book.root / ".cache" / "sozluk" / "retired").exists()
    from sozluk import retire
    assert not retire.file_of(book.folder).exists(), "the note of the open review went when it passed"


def test_stamps_that_match_nothing_retire_nothing(tmp_path, monkeypatch):
    """A kitap whose stamps come out otherwise: the stamps of the files match no text any more. No stamp is
    read to decide what is retired, so nothing is deleted and nobody is started."""
    book = Book(tmp_path, monkeypatch)
    assert set(book.rounds("people").go()[name] for name in PEOPLE) <= DONE
    translated(book, "çeviri", "tr", "ja")
    before = of_selim(book)
    run = book.rounds("people")
    assert set(run.go()[name] for name in PEOPLE) <= DONE
    assert run.started == [] and run.ran == [] and of_selim(book) == before


def test_nothing_is_retired_while_the_names_are_open(tmp_path, monkeypatch):
    """The retire task has a gate of its own: while the names' review is open the writer is not at work, and
    nothing is taken away."""
    from sozluk import retire
    book = Book(tmp_path, monkeypatch)
    assert set(book.rounds("people").go()[name] for name in PEOPLE) <= DONE
    home = translated(book, "çeviri", "tr")
    lines = yaml.safe_load(book.names().file.read_text())
    lines[0]["native_why"] = "no source of the time gives one"
    book.names().file.write_text(yaml.safe_dump(lines, allow_unicode=True))
    run = book.rounds("people", agents={**AGENTS, "people-name-reviewer": lambda *_: None})
    session = run.workflow.session_id
    retire.note(book.folder, session, ["selim-i"])
    (home / "text" / "en.md").write_text((home / "text" / "en.md").read_text().replace("He changed", "He rewrote"))
    assert [(lang, part) for _, lang, part in retire.outdated(book.folder, session, ["selim-i"])] == [("tr", "text")]
    run.go()
    assert run.status("retire-people-translations") == "BLOCKED"
    assert run.message("retire-people-translations") == "waits for the review of the names of the people to pass"
    assert (home / "text" / "tr.md").read_text() == "çeviri" and run.ran == []


def test_a_role_the_writer_changed_after_a_failed_review_loses_its_key_and_keeps_its_text(tmp_path, monkeypatch):
    """A review fails the writer, and the writer changes `role` in entry.yaml. The English is noted when the
    failure asks the writer, so the change is the writer's: the key goes from each catalogue with its stamp,
    after a copy, and the text of the language stays."""
    book = Book(tmp_path, monkeypatch)
    assert set(book.rounds("people").go()[name] for name in PEOPLE) <= DONE
    home = translated(book, "çeviri", "tr", "ja")
    text = home / "text" / "en.md"
    text.write_text(text.read_text().replace("He changed its laws.", "He changed all its laws."))
    failed = []

    def reviewer(book_, tasks):
        task = tasks[0]
        prints = task.get_fingerprints()
        key = next(key for key in prints if "write-people" in str(key))
        if not failed:
            failed.append(True)
            return task.write_review({key: [{"id": "selim-i", "says": "he was sultan from 1512"}]}, prints)
        task.write_review({}, prints)

    def writer(book_, tasks):
        meta = yaml.safe_load((home / "entry.yaml").read_text())
        (home / "entry.yaml").write_text(yaml.safe_dump({**meta, "role": "Ottoman sultan, 1512 to 1520"},
                                                        allow_unicode=True))

    run = book.rounds("people", agents={**AGENTS, "people-reviewer": reviewer, "people-writer": writer})
    final = run.go()
    assert set(final[name] for name in PEOPLE) <= DONE, final
    assert run.started == ["people-reviewer", "people-writer", "people-reviewer"]
    assert run.ran == ["retire-people-translations"]
    for lang in ("tr", "ja"):
        assert (home / "text" / f"{lang}.md").read_text() == "çeviri"
        assert (home / "i18n" / f"{lang}.yaml").read_text() == 'entry.title: "Selim"\n'
        assert (home / "i18n" / "stamps" / f"{lang}.yaml").read_text() == \
            "# stamps\npages:\n  text: [aa, bb]\nstrings:\n  entry.title: 7a6c2990\n"
    copy = next((book.root / ".cache" / "sozluk" / "retired").iterdir())
    assert "entry.role" in (copy / "content/shared/glossary/selim-i/i18n/ja.yaml").read_text()
    assert [line.split(",")[0] for line in (copy / "retired.txt").read_text().splitlines()] == [
        "retired in ja: content/shared/glossary/selim-i/i18n/ja.yaml",
        "retired in tr: content/shared/glossary/selim-i/i18n/tr.yaml"]


def test_an_entry_another_story_made_is_not_rewritten_and_its_translation_stays(tmp_path, monkeypatch):
    """The second story of a person reads the entry as `existing`: an old text there fails nothing of this
    story, its writer is not asked to write it, and this story takes no translation of it away. The story that
    made the entry is the one whose check names it."""
    book = Book(tmp_path, monkeypatch)
    book.images = {"selim-i-portrait": "none"}
    book.rounds("people").go()
    home = book.entries / "selim-i"
    old = (home / "text" / "en.md").read_text().replace("He was born", "<!-- life -->\n\nHe was born")
    (home / "text" / "en.md").write_text(old)
    (home / "text" / "tr.md").write_text("eski")
    (home / "i18n" / "stamps").mkdir(parents=True)
    (home / "i18n" / "stamps" / "tr.yaml").write_text("pages:\n  text: ['0']\n")
    second_story(book)
    book.source("Selim I was sultan. Bayezid Pasha was a vizier.\n")

    def namer(book_, tasks):
        AGENTS["people-namer"](book_, tasks)
        lines = yaml.safe_load(book.names().file.read_text())
        lines[1]["not_same"] = [{"id": "sehzade-bayezid", "why": "that is the prince; this is the vizier"}]
        book.names().file.write_text(yaml.safe_dump(lines, allow_unicode=True))

    run = book.rounds("people", agents={**AGENTS, "people-namer": namer})
    statuses = run.go()
    assert {statuses[name] for name in PEOPLE} <= DONE, statuses
    assert (home / "text" / "en.md").read_text() == old and (home / "text" / "tr.md").read_text() == "eski"
    assert "retire-people-translations" not in run.ran
    book.story = "a-story"
    assert any("selim-i" in line and "<!-- life -->" in line for line in book.people_entries().lacks())


def test_an_entry_with_no_image_goes_through_and_is_read_as_reviewed(tmp_path, monkeypatch):
    """A person's text with no `@image` line: the writer's check passes, no finder is asked for that person,
    the review passes, and the placing still writes `<id>-portrait: none` into the book's names, which is how
    a second story reads that the entry is reviewed."""
    from sozluk.people import reviewed
    book = Book(tmp_path, monkeypatch)

    def writer(book_, tasks):
        AGENTS["people-writer"](book_, tasks)
        for id in ("selim-i", "sehzade-bayezid"):
            text = book.entries / id / "text" / "en.md"
            text.write_text(text.read_text().replace(f"@image {id}-portrait\n\n", ""))

    run = book.rounds("people", agents={**AGENTS, "people-writer": writer})
    final = run.go()
    assert set(final[name] for name in PEOPLE) <= DONE, final
    assert "people-image-finder" not in run.started and "@image" not in (
        book.entries / "selim-i" / "text" / "en.md").read_text()
    assert "place-person-images" in run.ran
    assert yaml.safe_load(glossary.names_file(book.folder).read_text()) == {
        "sehzade-bayezid-portrait": "none", "selim-i-portrait": "none"}
    assert reviewed(book.folder, "selim-i")
    again = book.rounds("people")
    assert set(again.go()[name] for name in PEOPLE) <= DONE and again.started == [] and again.ran == []


# The note's life, and what a retire may never do -------------------------------------------------------------

def edit(home, old="He changed its laws.", new="He changed all its laws."):
    text = home / "text" / "en.md"
    assert old in text.read_text()
    text.write_text(text.read_text().replace(old, new))


def asking(book, tmp_path, monkeypatch, *languages):
    """A reviewed story with a translated entry of Selim, and a session in which the writer was asked."""
    from sozluk import retire
    assert set(book.rounds("people").go()[name] for name in PEOPLE) <= DONE
    home = translated(book, "çeviri", *languages)
    retire.note(book.folder, "a-session", ["selim-i", "sehzade-bayezid"])
    return home


def test_a_note_of_an_earlier_run_is_dropped_with_a_line_and_retires_nothing(tmp_path, monkeypatch, capsys):
    """A run asks the writer, the writer does nothing and the run ends: its note stays. Later a hand changes a
    sentence. The next run drops the note with a line that names the entry, and takes no translation away."""
    from sozluk import retire
    book = Book(tmp_path, monkeypatch)
    assert set(book.rounds("people").go()[name] for name in PEOPLE) <= DONE
    home = translated(book, "çeviri", "tr", "ja")
    other = book.entries / "sehzade-bayezid" / "text" / "en.md"
    other.write_text(other.read_text() + "\n<!-- x -->\n")
    first = book.rounds("people", agents={**AGENTS, "people-writer": lambda *_: None})
    first.go()
    assert first.started == ["people-writer"] and retire.file_of(book.folder).is_file()
    assert set(retire.notes(book.folder, first.workflow.session_id)) == {"selim-i", "sehzade-bayezid"}
    assert retire.notes(book.folder, "another-session") == {} == retire.notes(book.folder, None)
    assert retire.outdated(book.folder, "another-session", ["selim-i"]) == []
    other.write_text(other.read_text().replace("\n<!-- x -->\n", ""))
    edit(home)
    before = of_selim(book)
    capsys.readouterr()
    run = book.rounds("people")
    final = run.go()
    assert set(final[name] for name in PEOPLE) <= DONE, final
    assert run.ran == [] and run.started == ["people-reviewer"] and of_selim(book) == before
    line = (f"dropped the note of an earlier run, {first.workflow.session_id}: nothing is retired from it. The "
            "English of sehzade-bayezid, selim-i differs from that note; a translation of it may be out of date, and no run says so")
    assert capsys.readouterr().out.count(line) == 1, "said once, when it is dropped"
    assert retire.unsaid(book.root) == [line], "and a launcher says it at its end"
    assert not retire.file_of(book.folder).exists()
    kept = next((book.root / ".cache" / "sozluk" / "retired").iterdir())
    assert "selim-i" in (kept / "a-story.yaml").read_text(), "the dropped note can still be read"


def test_the_note_is_in_a_folder_git_does_not_hold(tmp_path, monkeypatch):
    from sozluk import retire
    book = Book(tmp_path, monkeypatch)
    assert retire.file_of(book.folder) == book.root / ".cache" / "sozluk" / "asked" / "a-story.yaml"
    assert not (book.folder / ".plan" / "glossary" / "people-asked.yaml").exists()


def test_a_change_by_the_reviewer_retires_with_a_line_and_a_hand_between_runs_does_not(tmp_path, monkeypatch,
                                                                                         capsys):
    """The people's reviewer puts a word of the English right while it reviews. The translations of that entry
    are out of date like any other: they are retired by the same rule, from a note this session wrote when the
    review opened, and the line says whose work it was."""
    book = Book(tmp_path, monkeypatch)
    assert set(book.rounds("people").go()[name] for name in PEOPLE) <= DONE
    home = translated(book, "çeviri", "tr")
    edit(home, new="He changed its law.")  # a hand, between runs: this opens the review and retires nothing

    def reviewer(book_, tasks):
        assert (home / "text" / "tr.md").read_text() == "çeviri", "the hand's change took nothing away"
        if "its law." in (home / "text" / "en.md").read_text():
            edit(home, "He changed its law.", "He changed its laws again.")
        AGENTS["people-reviewer"](book_, tasks)

    run = book.rounds("people", agents={**AGENTS, "people-reviewer": reviewer})
    final = run.go()
    assert set(final[name] for name in PEOPLE) <= DONE, final
    assert run.started == ["people-reviewer"] and run.ran == ["retire-people-translations"]
    assert not (home / "text" / "tr.md").exists()
    said = [line for line in capsys.readouterr().out.splitlines() if line.startswith("retired in")]
    assert len(said) == 1 and "changed while its writer or its reviewer was at work" in said[0], \
        "the task itself prints the line as the file goes"
    from sozluk import retire
    assert not retire.file_of(book.folder).exists(), "the note goes once the review has passed"


def test_an_entry_that_cannot_be_read_retires_nothing(tmp_path, monkeypatch):
    """`entry.yaml` that does not parse, or a text that is gone, is a fault to report: no key, text or stamp of
    a translation is removed for it."""
    from sozluk import retire
    book = Book(tmp_path, monkeypatch)
    home = asking(book, tmp_path, monkeypatch, "tr", "ja")
    good = (home / "entry.yaml").read_text()
    for broken in ("title: [unclosed\n", "- a list\n", ""):
        (home / "entry.yaml").write_text(broken)
        before = of_selim(book)
        assert retire.state(home) is None
        assert retire.outdated(book.folder, "a-session", ["selim-i"]) == []
        assert retire.retire(book.folder, "a-session", ["selim-i"]) == [] and of_selim(book) == before
    (home / "entry.yaml").write_text(good)
    english = (home / "text" / "en.md").read_text()
    (home / "text" / "en.md").unlink()
    assert retire.outdated(book.folder, "a-session", ["selim-i"]) == []
    (home / "text" / "en.md").write_text(english)
    # a note that lacks a part, names an entry the story does not own, or is no mapping, reads as no change
    retire.file_of(book.folder).write_text(
        "session: a-session\nentries:\n  selim-i: {text: abc}\n  ghost: {text: x}\n  sehzade-bayezid: nonsense\n")
    assert [(h.name, lang, part) for h, lang, part in retire.outdated(book.folder, "a-session", ["selim-i"])] == [
        ("selim-i", "ja", "text"), ("selim-i", "tr", "text")], "only the part the note holds"
    assert retire.outdated(book.folder, "a-session", ["sehzade-bayezid"]) == []
    for nonsense in ("- a list\n", "selim-i: [unclosed\n"):
        retire.file_of(book.folder).write_text(nonsense)
        assert retire.outdated(book.folder, "a-session", ["selim-i"]) == []


def test_the_writer_is_never_noted_for_an_entry_another_story_made(tmp_path, monkeypatch):
    """Mutation M8: the note holds the entries this story made and no other, and an id of a note that is no
    longer this story's is not read."""
    from sozluk import retire
    book = Book(tmp_path, monkeypatch)
    home = asking(book, tmp_path, monkeypatch, "tr")
    edit(home)
    assert retire.outdated(book.folder, "a-session", ["sehzade-bayezid"]) == []
    assert retire.retire(book.folder, "a-session", []) == [] and (home / "text" / "tr.md").exists()
    second_story(book)
    book.source("Selim I was sultan. Bayezid Pasha was a vizier.\n")

    def namer(book_, tasks):
        AGENTS["people-namer"](book_, tasks)
        lines = yaml.safe_load(book.names().file.read_text())
        lines[1]["not_same"] = [{"id": "sehzade-bayezid", "why": "that is the prince; this is the vizier"}]
        book.names().file.write_text(yaml.safe_dump(lines, allow_unicode=True))

    def reviewer(book_, tasks):
        if any(task.get_name() == "review-people" for task in tasks):
            noted.append(set(retire.notes(book.folder, run.workflow.session_id)))
        AGENTS["people-reviewer"](book_, tasks)

    noted = []
    run = book.rounds("people", agents={**AGENTS, "people-namer": namer, "people-reviewer": reviewer})
    final = run.go()
    assert set(final[name] for name in PEOPLE) <= DONE, final
    assert noted == [{"bayezid-pasha"}], "the entry of Selim is another story's: `existing` is never noted"


def test_the_first_note_of_a_session_stays_when_the_writer_is_asked_again(tmp_path, monkeypatch):
    """Mutation M7: the writer is asked, changes the text, and is asked once more before the retire. The note
    still holds the English as it was before the first work, so the change is seen."""
    from sozluk import retire
    book = Book(tmp_path, monkeypatch)
    home = asking(book, tmp_path, monkeypatch, "tr")
    edit(home)
    retire.note(book.folder, "a-session", ["selim-i", "sehzade-bayezid"])
    assert [(lang, part) for _, lang, part in retire.outdated(book.folder, "a-session", ["selim-i"])] == [
        ("tr", "text")]
    assert len(retire.retire(book.folder, "a-session", ["selim-i"])) == 1
    # after the retire the note holds the English as it stands: a new translation is not taken away again
    (home / "text" / "tr.md").write_text("yeni çeviri")
    retire.note(book.folder, "a-session", ["selim-i"])
    assert retire.outdated(book.folder, "a-session", ["selim-i"]) == []


def test_a_text_that_kitap_stamps_the_same_retires_nothing(tmp_path, monkeypatch):
    """Other line breaks, spaces at the end of a line, more empty lines between two paragraphs, a word bound to
    an entry: kitap's stamp of each block is the same (stampOf and blocksOf in kitap's stamps.mjs), so no
    translation is out of date."""
    from sozluk import retire
    book = Book(tmp_path, monkeypatch)
    home = asking(book, tmp_path, monkeypatch, "tr", "ja")
    text = home / "text" / "en.md"
    was = text.read_text()
    text.write_text(was.replace("He changed its laws.", "He changed  \nits\tlaws.  ").replace("\n\n", "\n\n\n \n")
                    .replace("the state", "[the state](#state)") + "\n\n")
    assert text.read_text() != was
    assert retire.outdated(book.folder, "a-session", ["selim-i"]) == []
    assert retire.plain("A  b\nc.\n\n\n \n[D](#d) e.\n") == "A b c.\n\nD e."
    # two paragraphs made one is a change kitap sees
    text.write_text(was.replace("\n\n", "\n", 1))
    assert {part for *_, part in retire.outdated(book.folder, "a-session", ["selim-i"])} == {"text"}


def test_every_copy_is_made_before_anything_is_removed(tmp_path, monkeypatch):
    """A copy that fails stops the retire with every file as it was. Mutation M2c: the stamps file and the
    catalogue are in the copy too."""
    import shutil

    from sozluk import retire
    book = Book(tmp_path, monkeypatch)
    home = asking(book, tmp_path, monkeypatch, "tr", "ja")
    edit(home)
    meta = yaml.safe_load((home / "entry.yaml").read_text())
    (home / "entry.yaml").write_text(yaml.safe_dump({**meta, "role": "Sultan of the Ottomans"}, allow_unicode=True))
    before, real, calls = of_selim(book), shutil.copy2, []

    def failing(source, target):
        calls.append(source)
        if len(calls) == 4:
            raise OSError("no room on the disk")
        return real(source, target)

    monkeypatch.setattr(shutil, "copy2", failing)
    with pytest.raises(OSError, match="no room"):
        retire.retire(book.folder, "a-session", ["selim-i"])
    assert of_selim(book) == before, "nothing was removed"
    assert not list((book.root / ".cache" / "sozluk" / "retired").glob("*/plan.txt"))
    assert retire.unsaid(book.root) == []
    monkeypatch.setattr(shutil, "copy2", real)
    said = retire.retire(book.folder, "a-session", ["selim-i"], now=0)
    copy = book.root / ".cache" / "sozluk" / "retired" / "19700101T000000"
    for lang in ("tr", "ja"):
        for file in (f"text/{lang}.md", f"i18n/{lang}.yaml", f"i18n/stamps/{lang}.yaml"):
            assert (copy / "content/shared/glossary/selim-i" / file).read_text() == before[file], file
    assert (copy / "plan.txt").read_text().splitlines() == said == (copy / "retired.txt").read_text().splitlines()
    assert len(said) == 4


def test_a_retire_that_is_killed_halfway_has_said_what_it_did(tmp_path, monkeypatch):
    """Each line is given out as its file goes. A run that dies after the first has that line on disk, the
    plan names what was still to go, and the next launcher says the line."""
    from sozluk import retire
    book = Book(tmp_path, monkeypatch)
    home = asking(book, tmp_path, monkeypatch, "tr", "ja")
    edit(home)
    heard = []

    def say(line):
        heard.append(line)
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        retire.retire(book.folder, "a-session", ["selim-i"], say=say, now=0)
    copy = book.root / ".cache" / "sozluk" / "retired" / "19700101T000000"
    assert len(heard) == 1 and heard[0].startswith("retired in ja: ")
    assert (copy / "retired.txt").read_text().splitlines() == heard
    assert len((copy / "plan.txt").read_text().splitlines()) == 2
    assert not (home / "text" / "ja.md").exists() and (home / "text" / "tr.md").exists()
    assert retire.unsaid(book.root) == heard and retire.unsaid(book.root) == []
    # the note is as it was, so the next round of the same session takes the rest away, under a new folder
    rest = retire.retire(book.folder, "a-session", ["selim-i"], now=0)
    assert len(rest) == 1 and rest[0].startswith("retired in tr: ") and "19700101T000000x/" in rest[0]


def test_a_key_is_taken_out_of_a_catalogue_of_any_shape(tmp_path, monkeypatch):
    """A value over several lines, a quoted key, a nested catalogue: the key goes, every other key keeps its
    value, and the file can be read."""
    from sozluk import retire
    book = Book(tmp_path, monkeypatch)
    home = asking(book, tmp_path, monkeypatch, "tr")
    catalogue = home / "i18n" / "tr.yaml"
    shapes = {
        '# head\n\n# Selim I\nentry.title: "Selim"\n\n# Sultan\nentry.role: >-\n  padişah\n  ve halife\n\n'
        '# 1470\nentry.born: "1470"\n': {"entry.title": "Selim", "entry.born": "1470"},
        '"entry.role": "padişah"\nentry.title: Selim\n': {"entry.title": "Selim"},
        'entry.role: |\n  padişah\nentry.title: Selim\n': {"entry.title": "Selim"},
        'entry:\n  title: Selim\n  role: padişah\n': {"entry": {"title": "Selim"}},
    }
    for text, wanted in shapes.items():
        catalogue.write_text(text)
        retire._uncatalogue(catalogue, "role")
        assert yaml.safe_load(catalogue.read_text()) == wanted, text
    # a key on a line of its own goes as a line: the comments and the other lines are as they were
    catalogue.write_text('# head\nentry.title: "Selim"\nentry.role: "padişah"\n')
    retire._uncatalogue(catalogue, "role")
    assert catalogue.read_text() == '# head\nentry.title: "Selim"\n'


def test_an_image_line_added_later_reaches_the_finder(tmp_path, monkeypatch):
    """An entry went through with no image, and the book's names say `<id>-portrait: none`: no picture was asked
    for. That is not "never look". When the text gains its `@image` line, the finder is asked, its image is
    reviewed and takes the place of the `none`. A `none` the finder answered is not asked again."""
    from sozluk.people import PersonImages
    book = Book(tmp_path, monkeypatch)

    def writer(book_, tasks):
        AGENTS["people-writer"](book_, tasks)
        text = book.entries / "selim-i" / "text" / "en.md"
        text.write_text(text.read_text().replace("@image selim-i-portrait\n\n", ""))

    first = book.rounds("people", agents={**AGENTS, "people-writer": writer})
    assert set(first.go()[name] for name in PEOPLE) <= DONE
    held = yaml.safe_load(glossary.names_file(book.folder).read_text())
    assert held == {"sehzade-bayezid-portrait": "none", "selim-i-portrait": "none"}
    images = PersonImages(book.folder)
    assert images.asked() == [], "the finder answered for Bayezid, and nothing is asked for Selim"

    text = book.entries / "selim-i" / "text" / "en.md"
    start, rest = text.read_text().split("\n\n", 1)
    text.write_text(f"{start}\n\n@image selim-i-portrait\n\n{rest}")
    assert images.asked() == ["selim-i-portrait"]
    folder = book.folder / "shared" / "images" / "selim-portrait-c8f775"
    (folder / "i18n").mkdir(parents=True)
    (folder / "image.yaml").write_text("caption: Selim.\ncredit: A museum.\nfile: a.jpg\n")
    (folder / "a.jpg").write_bytes(b"jpg")

    def finder(book_, tasks):
        rows = yaml.safe_load(images.file.read_text())
        images.file.write_text(yaml.safe_dump(
            [*rows, {"placeholder": "selim-i-portrait", "image": "selim-portrait-c8f775", "moved": True}]))
        (book.root / "content" / "shared" / "images").mkdir(parents=True, exist_ok=True)
        folder.rename(book.root / "content" / "shared" / "images" / folder.name)

    run = book.rounds("people", agents={**AGENTS, "people-image-finder": finder})
    final = run.go()
    assert set(final[name] for name in PEOPLE) <= DONE, {name: run.last[name] for name in PEOPLE}
    assert "people-image-finder" in run.started and "place-person-images" in run.ran
    assert yaml.safe_load(glossary.names_file(book.folder).read_text()) == {
        "sehzade-bayezid-portrait": "none", "selim-i-portrait": "selim-portrait-c8f775"}
    again = book.rounds("people")
    assert set(again.go()[name] for name in PEOPLE) <= DONE and again.started == [] and again.ran == []


def test_a_number_at_the_start_of_a_paragraph_is_no_list(tmp_path, monkeypatch):
    from sozluk.people import text_lacks
    assert not [line for line in text_lacks("1520.5 was no year. He ruled.\n\nHe was born in 1470.\n", "x")
                if "list" in line]
    assert [line for line in text_lacks("He ruled.\n\n1. He was born in 1470.\n", "x") if "list" in line]

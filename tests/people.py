"""A small book whose stories have people, the starter workflow `glossary` loaded in Winslow for it, and stand-ins
for its agents and a launcher's rounds. No agent here is a model: each is a function that writes what its role
writes, from what the test gives the book.

A round checks every task, runs each FAILED task that nothing holds, and starts an agent for each agent name with
a task that asks. So a test sees which agents a run starts, in which order, and that a second run starts none."""

import shutil
import stat
import sys
from pathlib import Path

import yaml
from winslow.orchestrator import Orchestrator
from winslow.review import Reviewer
from winslow.session import Session
from winslow.task.status import unsatisfied

from sozluk import glossary
from sozluk.glossary import Entries, EntryImages, Terms
from sozluk.people import PeopleNames, PersonEntries, PersonImages

TEMPLATE = Path(__file__).parents[1] / "book"
PAGES = {
    "010-court": "Selim rules the state. Bayezid waits in the east. They sail to [Lipara](@lipara).\n",
    "020-war": "Selim marches against Bayezid. The ships carry the corvus.\n",
    "030-end": "Selim wins the war. Bayezid is dead.\n",
}
PICKS = [
    {"name": "Selim", "who": "Ottoman sultan from 1512", "why": "the story follows his war", "page": "court",
     "word": "Selim", "earlier": [], "later": {"page": "war", "word": "Selim"}},
    {"name": "Bayezid", "who": "his brother and rival", "why": "the war is against him", "page": "court",
     "word": "Bayezid", "earlier": [], "later": {"page": "war", "word": "Bayezid"}},
]
# what the stand-in namer finds, by the story's name: the id, the title, the identifier
FOUND = {"Selim": ("selim-i", "Selim I", "Q1"), "Bayezid": ("sehzade-bayezid", "Şehzade Bayezid", "Q2")}
TERMS = [{"id": "corvus", "title": "Corvus", "what": "a boarding bridge", "page": "war", "word": "corvus",
          "entry": "new"}]
TEXT = ("{title} matters because of what he did to the state.\n\n@image {id}-portrait\n\n"
        "He changed its laws.\n\nHe was born in a palace.\n\nHe died in a tent.\n")
CHECK = "#!/bin/sh\necho ok\n"


def person(id, title, wikidata, also=(), **more):
    """A person's entry.yaml as the writer writes it."""
    return {"kind": "person", "title": title, "also": list(also), "wikidata": wikidata, "born": "about 1470",
            "died": "1520", "role": "Ottoman sultan from 1512", "sources": ["A history."], "native": "none", **more}


class Book:
    def __init__(self, tmp_path, monkeypatch, pages=PAGES, story="a-story"):
        self.root, self.monkeypatch, self.story = tmp_path / "book", monkeypatch, story
        self.picks, self.found, self.terms = [dict(p) for p in PICKS], dict(FOUND), [dict(t) for t in TERMS]
        # the image the stand-in finder gives each placeholder: `none` where a test names nothing
        self.images = {}
        shutil.copytree(TEMPLATE / "workflows", self.root / "workflows")
        self.add_story(story, pages)
        binary = self.root / "node_modules" / ".bin" / "kitap"
        binary.parent.mkdir(parents=True)
        binary.write_text(CHECK)
        binary.chmod(binary.stat().st_mode | stat.S_IXUSR)
        monkeypatch.chdir(self.root)

    @property
    def folder(self):
        return self.root / "content" / self.story

    @property
    def entries(self):
        return self.root / "content" / "shared" / "glossary"

    def add_story(self, story, pages):
        for page, english in pages.items():
            at = self.root / "content" / story / "pages" / page
            (at / "text").mkdir(parents=True)
            (at / "page.yaml").write_text("date: 1512\n")
            (at / "text" / "en.md").write_text(english)
        (self.root / "content" / story / ".plan" / "glossary").mkdir(parents=True)
        (self.root / "content" / story / "story.yaml").write_text(f"id: {story}\nlanguages: [en]\n")
        self.entries.mkdir(parents=True, exist_ok=True)

    def page(self, id):
        return glossary.pages(self.folder)[id] / "text" / "en.md"

    def names(self):
        return PeopleNames(self.folder)

    def people_entries(self):
        return PersonEntries(self.folder)

    def source(self, text=None):
        """The one fetched source of the story's names. With no text it is kept as it stands."""
        file = self.folder / ".names-people" / "a.txt"
        file.parent.mkdir(exist_ok=True)
        if text or not file.is_file():
            file.write_text(text or "Selim I was sultan. Şehzade Bayezid was his brother.\n")
        return str(file.relative_to(self.root))

    def name_line(self, name, entry="new", **more):
        id, title, wikidata = self.found[name]
        return {"name": name, "id": id, "title": title, "also": [name] if name != title else [],
                "wikidata": wikidata, "entry": entry, "not_same": [],
                "sources": [{"file": self.source(), "quote": f"{title} was"}],
                **({"native": "none", "native_why": "no source gives one"} if entry == "new" else {}), **more}

    def write_entry(self, id, title, wikidata, also=(), text=TEXT, **more):
        (self.entries / id / "text").mkdir(parents=True, exist_ok=True)
        (self.entries / id / "entry.yaml").write_text(
            yaml.safe_dump(person(id, title, wikidata, also, **more), allow_unicode=True))
        (self.entries / id / "text" / "en.md").write_text(text.format(title=title, id=id))

    def bind(self, page, word, id):
        file = self.page(page)
        file.write_text(file.read_text().replace(word, f"[{word}](#{id})", 1))

    def load(self, *kinds):
        """The workflow for a run, as `winslow show --initialize` builds it: a new session on the same disk."""
        for name in [name for name in sys.modules if name == "workflows" or name.startswith("workflows.")]:
            del sys.modules[name]
        self.monkeypatch.setattr(sys, "argv", ["winslow", "show", "--workflow", "glossary", "--initialize",
                                               "--story", self.story, "--kinds", *kinds])
        base, unknown = Orchestrator.parse_args()
        orchestrator = Orchestrator(base, unknown_args=unknown)
        orchestrator.workflow_registry.collect_classes(orchestrator.directory)
        orchestrator._collect_caches()
        kind = orchestrator.workflow_registry["glossary"]
        workflow = kind(orchestrator.orchestrator_config, orchestrator._parse_workflow_args(kind),
                        root_dir=orchestrator.directory)
        workflow.initialize_tasks()
        Session(workflow)
        workflow.runner.check_eligibility(workflow.tasks)
        return workflow

    def rounds(self, *kinds, agents=None):
        return Rounds(self, self.load(*kinds), agents or AGENTS)


class Rounds:
    """One run of a launcher on a session of `glossary`."""

    def __init__(self, book, workflow, agents):
        self.book, self.workflow, self.agents = book, workflow, agents
        self.started, self.ran, self.last, self.asked = [], [], {}, {}

    def tasks(self):
        return {task.get_name(): task for task in self.workflow.tasks}

    def task(self, name):
        return self.tasks()[name]

    def batch(self, mode, tasks):
        said, runner = {}, type(self.workflow.runner)
        original = runner.set_status

        def set_status(inner, task, status, batch_uuid, *args, **more):
            said[task.identity_key] = (more.get("message"), more.get("context"))
            return original(inner, task, status, batch_uuid, *args, **more)

        runner.set_status = set_status
        try:
            getattr(self.workflow.runner, mode)(tasks)
        finally:
            runner.set_status = original
        for task in tasks:
            message, context = said.get(task.identity_key, (None, None))
            self.last[task.get_name()] = (str(self.workflow.store[task]), message, context)
        return self.last

    def check(self):
        self.last = {}
        self.batch("check", list(self.workflow.tasks))
        return {name: status for name, (status, _, _) in self.last.items()}

    def status(self, name):
        return self.last[name][0]

    def message(self, name):
        return self.last[name][1]

    def context(self, name):
        return self.last[name][2] or {}

    def held(self, task):
        if unsatisfied(task.dependent_tasks, self.workflow.store):
            return True
        gates, can_run = self.workflow.runner.gate_results(task)
        return any(gate.passed is False for gate in (*gates, can_run))

    def round(self):
        """Returns the agent names it started."""
        self.check()
        free = [task for name, task in self.tasks().items() if self.status(name) == "FAILED" and not self.held(task)]
        if free:
            self.batch("run", free)
            self.ran += [task.get_name() for task in free]
            self.check()
        started, asks = [], {name: self.last[name][1:] for name in self.tasks()
                             if self.status(name) == "ACTION REQUIRED"}
        if asks == self.asked:
            # as a launcher does: where a round of agents changed nothing that is asked, no agent is started again
            return []
        self.asked = asks
        for agent in dict.fromkeys(task.get_agent_name() for task in self.workflow.tasks):
            mine = [task for name, task in self.tasks().items()
                    if task.get_agent_name() == agent and name in asks]
            if not mine:
                continue
            started.append(agent)
            self.agents[agent](self.book, mine)
        self.started += started
        return started

    def go(self, most=30):
        """Rounds until one neither runs a task nor starts an agent. Returns the statuses of the last check."""
        for _ in range(most):
            ran = len(self.ran)
            if not self.round() and len(self.ran) == ran:
                return self.check()
        raise AssertionError(f"the rounds do not end: ran {self.ran[-6:]}, started {self.started[-6:]}")


# The agents ------------------------------------------------------------------------------------------------------

def pick(book, tasks):
    from sozluk.people import People
    People(book.folder).file.write_text(yaml.safe_dump(book.picks, allow_unicode=True))


def name(book, tasks):
    """The namer: a line for each picked person. A person the book has under the found id is `existing`."""
    lines = []
    for picked in book.picks:
        id = book.found[picked["name"]][0]
        mine = id in getattr(book, "made", set())
        there = (book.entries / id / "entry.yaml").is_file() and not mine
        lines.append(book.name_line(picked["name"], "existing" if there else "new"))
    book.names().file.write_text(yaml.safe_dump(lines, allow_unicode=True))


def write(book, tasks):
    """The writer: the entry of each new person, the story's name under `also`, and each name bound once."""
    book.made = getattr(book, "made", set())
    for p in book.people_entries().persons():
        id, folder = str(p["id"]), book.entries / str(p["id"])
        if p["entry"] == "new" and not (folder / "entry.yaml").is_file():
            book.write_entry(id, p["title"], p["wikidata"], p["also"])
            book.made.add(id)
        meta = yaml.safe_load((folder / "entry.yaml").read_text())
        if p["name"] != meta["title"] and p["name"] not in meta["also"]:
            meta["also"].append(p["name"])
            (folder / "entry.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True))
        if f"](#{id})" not in book.page(p["page"]).read_text():
            book.bind(p["page"], p["word"], id)


def find(book, tasks):
    images = PersonImages(book.folder)
    images.file.write_text(yaml.safe_dump([
        {"placeholder": name, "image": book.images[name]} if book.images.get(name, "none") != "none" else
        {"placeholder": name, "image": "none", "tried": ["from life: nothing", "a statue: nothing", "a coin: nothing"]}
        for name in images.asked()]))


def review(book, tasks):
    """A reviewer that passes the work as it stands."""
    for task in tasks:
        assert isinstance(task, Reviewer)
        task.write_review({}, task.get_fingerprints())


def pick_terms(book, tasks):
    Terms(book.folder).file.write_text(yaml.safe_dump(book.terms))


def write_terms(book, tasks):
    for term in Terms(book.folder).read():
        folder = book.entries / term["id"]
        (folder / "text").mkdir(parents=True, exist_ok=True)
        (folder / "entry.yaml").write_text(yaml.safe_dump({"title": term["title"], "sources": ["P"]}))
        (folder / "text" / "en.md").write_text(f"A {term['id']}.\n\n@image {term['id']}-model\n")
        if f"](#{term['id']})" not in book.page(term["page"]).read_text():
            book.bind(term["page"], term["word"], term["id"])


def find_term_images(book, tasks):
    images = EntryImages(book.folder)
    images.file.write_text(yaml.safe_dump([{"placeholder": name, "image": "none"} for name in images.asked()]))


AGENTS = {"people-picker": pick, "people-reviewer": review, "people-namer": name, "people-name-reviewer": review,
          "people-writer": write, "people-image-finder": find, "glossary-picker": pick_terms,
          "glossary-writer": write_terms, "glossary-image-finder": find_term_images, "glossary-reviewer": review}
PEOPLE = ["pick-people", "review-people-list", "name-people", "review-people-names", "write-people",
          "find-person-images", "review-people", "place-person-images", "retire-people-translations"]
OF_TERMS = ["pick-terms", "write-entries", "find-entry-images", "review-entries", "place-entry-images"]
DONE = {"COMPLETED", "COMPLETED PREVIOUSLY"}

__all__ = ["AGENTS", "DONE", "FOUND", "OF_TERMS", "PAGES", "PEOPLE", "PICKS", "TERMS", "TEXT", "Book", "Entries",
           "Rounds", "person"]

"""A small book with a glossary in a temporary folder, the starter workflow `translation` loaded in Winslow for
it, and stand-ins for everything a run reaches: Cloudflare, the day's ledger, kitap's command, the agents and a
launcher's rounds. It follows the book of lisan's own tests, which a package cannot import.

No test here reaches the network or pays for a call: tests/conftest.py refuses a request, and `Book` puts its
own `send` in the place of lisan's door."""

import hashlib
import re
import shutil
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml
from lisan import budget, cloudflare, constraints, doors, launch, models, record
from lisan.models import resolve
from lisan.pages import StoryPages
from winslow.orchestrator import Orchestrator
from winslow.review import Reviewer
from winslow.session import Session
from winslow.task.status import unsatisfied

from sozluk.cleantext import clean
from sozluk.translation import GlossaryEntries

TEMPLATE = Path(__file__).parents[1] / "book"
# What stands for the token in the server's environment. It is no token of any account.
TOKEN = "FAKE-TOKEN-0123456789"
STORY = "a-story"
T0 = datetime(2026, 12, 24, 12, tzinfo=timezone.utc).timestamp()
GEMMA = resolve("gemma-4")
PAGES = {
    "010-sea/010-mylae": "The Romans fit their ships with the [corvus](#corvus), a bridge.\n\n"
                         "They sailed to [Lipara](@lipara).\n",
    "010-sea/020-ecnomus": "The [quinquereme](#quinquereme) was the ship of the line.\n",
    "020-land": "The army marched.\n",
}
TERMS = [{"id": "corvus", "title": "Corvus", "what": "a boarding bridge", "page": "mylae", "word": "corvus",
          "entry": "new"},
         {"id": "quinquereme", "title": "Quinquereme", "what": "a warship", "page": "ecnomus",
          "word": "quinquereme", "entry": "new"}]
ENTRIES = {"corvus": "A corvus was a boarding bridge.\n\n@image corvus-model\n",
           "quinquereme": "A quinquereme was a warship with five files of rowers.\n\n@image five\n"}


def sources(name):
    """Two sources of a term, each a file of its own with a sentence that writes the term."""
    return [{"file": "sources/a.txt", "quote": f"Gemide bir {name} vardı."},
            {"file": "sources/b.txt", "quote": f"Romalılar {name} kullandı."}]


FORMS = {"corvus": {"name": "korvus", "status": "sourced", "sources": sources("korvus")},
         "quinquereme": {"name": "beşli", "status": "sourced", "sources": sources("beşli")}}
# a term that was looked for and not found: an answer, which holds its entry back
UNSOURCED = {"status": "unsourced", "tried": ["Türk Ansiklopedisi: no article", "a naval history: no word for it"]}


def cut(md):
    return [block.strip() for block in re.split(r"\n\s*\n", md) if block.strip()]


class Cutter:
    """A stand-in for kitap's cutter. A stamp reads a text without its bindings, as kitap's does."""

    cut = staticmethod(cut)

    @staticmethod
    def stamps(md):
        return [hashlib.sha256(" ".join(block.split()).encode()).hexdigest()[:8] for block in cut(clean(md))]


class Reply:
    def __init__(self, body):
        self.status_code, self.body, self.headers = 200, body, {}

    def json(self):
        return self.body


# The stand-in for the book's kitap command, with what the real one does that a test leans on (kitap's
# src/translate.mjs): `--check --json` names a page or a bound entry with no text, a page whose glossary ids
# differ from its English, and an entry with no title in the language; `--stamp` stamps the story's pages and
# the own text of each entry the story binds, each in its folder.
BINARY = '''#!@PYTHON@
import json, re, sys
from pathlib import Path
sys.path.insert(0, "@TESTS@")
from book import Cutter
args = sys.argv[1:]
lang, story = args[1], args[args.index("--story") + 1]
fake, folder, glossary = Path(".fake"), Path("content") / story, Path("content/shared/glossary")
fake.mkdir(exist_ok=True)
with (fake / "calls").open("a") as calls:
    calls.write(" ".join(args) + "\\n")
ids = lambda md: sorted(set(re.findall(r"\\]\\(#([^)\\s]+)\\)", md)))
listed = re.search(r"^languages: \\[(.*?)\\]", (folder / "story.yaml").read_text(), re.M).group(1).split(", ")
pages = sorted(file.parent.parent for file in folder.glob("pages/**/text/en.md"))
bound = sorted({id for page in pages for id in ids((page / "text" / "en.md").read_text())})
if "--check" in args:
    if lang not in listed:
        sys.exit(f"add {lang} to languages in story.yaml")
    problems = []
    for page in pages:
        where, text = str(page.relative_to(folder)), page / "text" / f"{lang}.md"
        if not text.exists():
            problems.append({"where": where, "kind": "text", "line": f"no text/{lang}.md"})
        elif ids(text.read_text()) != ids((page / "text" / "en.md").read_text()):
            problems.append({"where": where, "kind": "terms", "line": "glossary ids differ"})
    for id in bound:
        entry = glossary / id
        # as kitap from its people entries on: an entry with no text in the language is shown in English, and
        # is no problem; a page of the language then need not bind it
        if (fake / "people").exists() and not (entry / "text" / f"{lang}.md").exists():
            continue
        if not (entry / "text" / f"{lang}.md").exists():
            problems.append({"where": str(entry), "kind": "text", "line": f"no text/{lang}.md"})
        catalogue = entry / "i18n" / f"{lang}.yaml"
        if not catalogue.exists() or "entry.title" not in catalogue.read_text():
            problems.append({"where": str(catalogue), "kind": "catalogue", "line": "1 empty, entry.title"})
    print(json.dumps(problems))
elif "--stamp" in args and lang in listed:
    def stamp(home, texts):
        lines = [f"  {key}: [{', '.join(Cutter.stamps(english.read_text()))}]\\n"
                 for key, english in texts if english.with_name(f"{lang}.md").exists()]
        out = home / "i18n" / "stamps" / f"{lang}.yaml"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("# stamps\\npages:\\n" + "".join(lines) + "strings: []\\n")
    stamp(folder, [(re.sub(r"^[0-9]+-", "", page.name), page / "text" / "en.md") for page in pages])
    for id in bound:
        stamp(glossary / id, [("text", glossary / id / "text" / "en.md")])
'''.replace("@PYTHON@", sys.executable).replace("@TESTS@", str(Path(__file__).parent))


class Book:
    """`glossary`: the story has its list of terms. `pages`: the story's English texts. `forms`: the terms file
    of `tr`, or None where the book has none. `used` is the day's figure as Cloudflare gives it. Each call to a
    model costs its whole ceiling, so a test knows to the text where a day's room ends."""

    def __init__(self, tmp_path, monkeypatch, glossary=True, forms=FORMS, used=0, pages=PAGES, template=TEMPLATE):
        self.root, self.ledger, self.monkeypatch = tmp_path / "book", tmp_path / "ledger", monkeypatch
        # the story a run is of: a test with a second story names it here
        self.story, self.entries = STORY, self.root / "content" / "shared" / "glossary"
        self.clock, self.used, self.calls, self.figures = T0, used, [], 0
        # what the stand-in finder of terms finds, by entry id
        self.found = dict(FORMS)
        # the word a stand-in binds to an entry in a page, where it is not the entry's id
        self.words = {}
        # The units of the book's workflow. With lisan's own starter, the workflow of a book that has no
        # glossary at all, it is the pages alone.
        self.unit_kinds = (StoryPages, GlossaryEntries) if template == TEMPLATE else (StoryPages,)
        shutil.copytree(template / "workflows", self.root / "workflows")
        for page, english in pages.items():
            file = self.folder / "pages" / page / "text" / "en.md"
            file.parent.mkdir(parents=True)
            file.write_text(english)
            (file.parent.parent / "page.yaml").write_text("date: 260 BC\n")
        (self.folder / "story.yaml").write_text(f"id: {STORY}\nlanguages: [en]\ndefault_language: en\n")
        for id, english in ENTRIES.items():
            (self.entries / id / "text").mkdir(parents=True)
            (self.entries / id / "entry.yaml").write_text(yaml.safe_dump({"title": id.title(), "sources": ["P"]}))
            (self.entries / id / "text" / "en.md").write_text(english)
        if glossary:
            (self.folder / ".plan" / "glossary").mkdir(parents=True)
            (self.folder / ".plan" / "glossary" / "terms.yaml").write_text(yaml.safe_dump(TERMS))
        if forms is not None:
            self.forms("tr", forms)
        binary = self.root / "node_modules" / ".bin" / "kitap"
        binary.parent.mkdir(parents=True)
        binary.write_text(BINARY)
        binary.chmod(binary.stat().st_mode | stat.S_IXUSR)
        monkeypatch.setitem(models.ROUTES, "de", "gemma-4")
        monkeypatch.setenv(cloudflare.TOKEN_VARIABLE, TOKEN)
        monkeypatch.chdir(self.root)
        monkeypatch.setattr(doors, "budget", self.budget)
        monkeypatch.setattr(doors, "blocks", lambda unit: Cutter)
        monkeypatch.setattr(doors, "send", self.send)
        # No review waits for its work to be quiet.
        monkeypatch.setattr(constraints, "QUIET", 0)

    # the doors -------------------------------------------------------------------------------------------------

    @property
    def folder(self):
        return self.root / "content" / self.story

    def budget(self, card=None):
        return budget.Budget(session=card or doors.card_name(self.root, self.story), dir=self.ledger,
                             now=lambda: self.clock, send=self.send, wait=lambda seconds: None,
                             warn=lambda line: None)

    def send(self, url, **kwargs):
        if url.endswith("/graphql"):
            self.figures += 1
            rows = [{"sum": {"totalNeurons": self.used}}]
            return Reply({"data": {"viewer": {"accounts": [{"aiInferenceAdaptiveGroups": rows}]}}, "errors": None})
        english = kwargs["json"]["messages"][1]["content"].removeprefix("<page>\n").removesuffix("\n</page>")
        self.calls.append(english)
        usage = {"prompt_tokens": 120, "completion_tokens": 20, "neurons": budget.ceiling(GEMMA, kwargs["json"])}
        # the model answers with the text it was given
        return Reply({"success": True, "result": {"response": english, "usage": usage}})

    def units(self):
        return [StoryPages(self.root, self.story), GlossaryEntries(self.root, self.story)]

    def glossary(self):
        return GlossaryEntries(self.root, self.story)

    def room_for(self, lang, count):
        """Sets the day's figure so that so many texts of the language fit, the pages first, and no more."""
        most = [constraints.most(unit, text, lang, doors.blocks) for unit in self.units() for text in unit.texts()]
        self.used = 10000 - sum(most[:count]) - 0.5

    def room_for_the_pages_and_one_entry(self, lang):
        """Room for every page and for one entry, whichever of the entries asks first: they are drafted side by
        side, and each asks the budget in a thread of its own."""
        pages, entries = ([constraints.most(unit, text, lang, doors.blocks) for text in unit.texts()]
                          for unit in self.units())
        assert max(entries) < sum(sorted(entries)[:2]), "no two entries fit where the largest one does"
        self.used = 10000 - sum(pages) - max(entries) - 0.5

    def second_story(self, listed="en"):
        """A second story that binds an entry of the first, and has its own list of terms."""
        other = self.root / "content" / "b-story"
        for page, english in (("010-fleet", "A [corvus](#corvus) on each ship.\n"), ("020-storm", "A storm.\n")):
            (other / "pages" / page / "text").mkdir(parents=True)
            (other / "pages" / page / "page.yaml").write_text("date: 256 BC\n")
            (other / "pages" / page / "text" / "en.md").write_text(english)
        (other / "story.yaml").write_text(f"id: b-story\nlanguages: [{listed}]\ndefault_language: en\n")
        (other / ".plan" / "glossary").mkdir(parents=True)
        (other / ".plan" / "glossary" / "terms.yaml").write_text(yaml.safe_dump(
            [{**TERMS[0], "page": "fleet", "entry": "existing"}]))
        self.story = "b-story"
        return other

    # the disk --------------------------------------------------------------------------------------------------

    def forms(self, lang, forms):
        file = self.root / "i18n" / "terms" / f"{lang}.yaml"
        if forms is None:
            file.unlink(missing_ok=True)
            return
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(yaml.safe_dump(forms, allow_unicode=True))

    def page(self, id, lang):
        return next(text for text in StoryPages(self.root, self.story).texts() if text.id == id).target(lang)

    def entry(self, id, lang="tr"):
        return self.entries / id / "text" / f"{lang}.md"

    def stamps(self, home, lang="tr"):
        file = home / "i18n" / "stamps" / f"{lang}.yaml"
        return yaml.safe_load(file.read_text())["pages"] or {} if file.exists() else None

    def record(self, home, lang="tr"):
        return record.lines(home, lang)

    def commands(self):
        calls = self.root / ".fake" / "calls"
        return calls.read_text().splitlines() if calls.exists() else []

    # Winslow ---------------------------------------------------------------------------------------------------

    def load(self, source, *languages, into_stamped=False):
        """The workflow for a run, as `winslow show --initialize` builds it: a new session on the same disk."""
        for name in [name for name in sys.modules if name == "workflows" or name.startswith("workflows.")]:
            del sys.modules[name]
        argv = ["winslow", "show", "--workflow", "translation", "--initialize", "--story", self.story,
                "--source", source, "--languages", *languages, *(["--into-stamped"] if into_stamped else [])]
        self.monkeypatch.setattr(sys, "argv", argv)
        base, unknown = Orchestrator.parse_args()
        orchestrator = Orchestrator(base, unknown_args=unknown)
        orchestrator.workflow_registry.collect_classes(orchestrator.directory)
        orchestrator._collect_caches()
        kind = orchestrator.workflow_registry["translation"]
        workflow = kind(orchestrator.orchestrator_config, orchestrator._parse_workflow_args(kind),
                        root_dir=orchestrator.directory)
        workflow.initialize_tasks()
        Session(workflow)
        workflow.runner.check_eligibility(workflow.tasks)
        return workflow

    def rounds(self, source, *languages, agents=None, **options):
        return Rounds(self, self.load(source, *languages, **options), source, languages, agents or AGENTS)


def label(task):
    lang = getattr(task, "lang", None)
    return f"{task.get_name()}-{lang}" if lang else task.get_name()


class Rounds:
    """One run of a launcher: its rounds on a session, with its run card. A round checks every task, runs each
    FAILED task that nothing holds, checks again where it ran one, asks lisan.launch.before_agents, and then
    starts an agent for each agent name with a task that asks. An agent here is a function that ends before
    the next step."""

    def __init__(self, book, workflow, source, languages, agents):
        self.book, self.workflow, self.source, self.languages = book, workflow, source, list(languages)
        self.agents, self.started, self.ran, self.last, self.said = agents, [], [], {}, None
        self.asked = {}
        self.card = launch.Card(book.root, book.story, None, dir=book.ledger, now=lambda: book.clock).open()

    def tasks(self):
        return {label(task): task for task in self.workflow.tasks}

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
            self.last[label(task)] = (str(self.workflow.store[task]), message, context)
        return self.last

    def check(self):
        self.last = {}
        return self.batch("check", list(self.workflow.tasks))

    def status(self, name):
        return self.last[name][0]

    def held(self, task):
        if unsatisfied(task.dependent_tasks, self.workflow.store):
            return True
        gates, can_run = self.workflow.runner.gate_results(task)
        return any(gate.passed is False for gate in (*gates, can_run))

    def round(self):
        """Returns the agent names it started."""
        self.card.tick()
        self.check()
        free = [task for name, task in self.tasks().items() if self.status(name) == "FAILED" and not self.held(task)]
        if free:
            self.batch("run", free)
            self.ran += [label(task) for task in free]
            self.check()
        self.said = launch.before_agents(self.book.root, self.book.story, self.source, self.languages,
                                         card=self.card, unit_kinds=self.book.unit_kinds)
        if self.said:
            return []
        started = []
        for agent in dict.fromkeys(task.get_agent_name() for task in self.workflow.tasks):
            mine = [task for name, task in self.tasks().items()
                    if task.get_agent_name() == agent and self.status(name) == "ACTION REQUIRED"]
            asks = [(label(task), self.last[label(task)][1]) for task in mine]
            # As a launcher does: an agent whose tasks ask the same thing after its run is started no more.
            if not mine or self.asked.get(agent) == asks:
                continue
            self.asked[agent] = asks
            started.append(agent)
            self.agents[next(iter(mine[0].get_groups()))](self.book, mine)
        self.started += started
        return started

    def go(self, most=30):
        """Rounds until one neither runs a task nor starts an agent. Returns the statuses of the last check."""
        for _ in range(most):
            ran = len(self.ran)
            if not self.round() and len(self.ran) == ran:
                return {name: status for name, (status, _, _) in self.check().items()}
        raise AssertionError(f"the rounds do not end: ran {self.ran[-6:]}, started {self.started[-6:]}")


# The agents ------------------------------------------------------------------------------------------------------

def translate(book, tasks):
    """The translator of the pages: the story's catalogue, and with the whole task the texts too."""
    unit = StoryPages(book.root, book.story)
    for task in tasks:
        if task.get_name() == "translate-pages-strings-claude":
            for text in unit.missing(task.lang):
                text.target(task.lang).write_text(clean(text.source.read_text()))
        catalogue = book.folder / "i18n" / f"{task.lang}.yaml"
        catalogue.parent.mkdir(parents=True, exist_ok=True)
        catalogue.write_text('title: "Deniz"\n')


def translate_glossary(book, tasks):
    """The glossary translator: each entry's title, the word of each term bound in its page, and with the whole
    task the entries' texts too. It works on the entries that are not held back, as its notes say."""
    unit = book.glossary()
    for task in tasks:
        if task.get_name() == "translate-entries-claude":
            for text in unit.missing(task.lang):
                text.target(task.lang).write_text(text.source.read_text())
        people = set(unit.person_ids())
        for id in unit.worked(task.lang):
            catalogue = unit.catalogue(id, task.lang)
            catalogue.parent.mkdir(parents=True, exist_ok=True)
            strings = {"entry.title": unit.forms(task.lang)[id]["name"]}
            if id in people:
                # a person's fixed line
                strings |= {"entry.born": "1470 dolayları", "entry.died": "1520", "entry.role": "Osmanlı padişahı"}
            catalogue.write_text(yaml.safe_dump(strings, allow_unicode=True))
        for folder in unit.images(unit.worked(task.lang)):
            caption = folder / "i18n" / f"{task.lang}.yaml"
            if not caption.is_file():
                caption.parent.mkdir(parents=True, exist_ok=True)
                caption.write_text('caption: "Bir resim."\n')
        words = {row["id"]: book.words.get(row["id"], row["id"]) for row in unit.rows()}
        for id, file in unit.bound_pages(task.lang):
            if not unit.bound(task.lang)[id] and id not in unit.unbound(task.lang):
                word = re.escape(words[id])
                file.write_text(re.sub(rf"(?<!\[)\b{word}\b", f"[{words[id]}](#{id})", file.read_text(), count=1))


def find_terms(book, tasks):
    """The glossary's name finder: a key for each entry that has none, from `book.found`. A term it does not
    find is written `unsourced`."""
    unit = book.glossary()
    for task in tasks:
        forms = dict(unit.forms(task.lang) or {})
        for id in unit.terms_lacking(task.lang):
            forms[id] = book.found.get(id, UNSOURCED)
        book.forms(task.lang, forms)


def review(book, tasks):
    """A reviewer that passes the work as it stands."""
    for task in tasks:
        assert isinstance(task, Reviewer)
        task.write_review({}, task.get_fingerprints())


AGENTS = {"translator": translate, "translation-reviewer": review, "glossary-translator": translate_glossary,
          "glossary-translation-reviewer": review, "glossary-name-finder": find_terms}
DONE = {"COMPLETED", "COMPLETED PREVIOUSLY", "SKIPPED"}

__all__ = ["AGENTS", "DONE", "ENTRIES", "FORMS", "PAGES", "STORY", "TERMS", "TOKEN", "UNSOURCED", "Book", "Rounds",
           "label", "sources"]

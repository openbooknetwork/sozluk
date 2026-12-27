"""The tasks of a glossary, for a book's own workflow to take up. Each is abstract. A book's `workflows/glossary/`
names a task of its own for each, on the base its other workflows start from, and says what depends on what:

    from sozluk import tasks
    from story.task import StoryTask          # the book's base, or sozluk.tasks.BookTask where it has none

    class PickTerms(tasks.PickTermsTask, StoryTask):
        pass

    class WriteEntries(tasks.WriteEntriesTask, StoryTask):
        dependencies = PickTerms

    class FindEntryImages(tasks.FindEntryImagesTask, StoryTask):
        dependencies = WriteEntries

    class ReviewEntries(tasks.ReviewEntriesTask, StoryTask):
        dependencies = (WriteEntries, FindEntryImages)

    class PlaceEntryImages(tasks.PlaceEntryImagesTask, StoryTask):
        dependencies = ReviewEntries

The people of a story are a second chain of the same workflow (book/workflows/glossary/ has all of it): pick,
review the list, name, review the names, write, find images, review, place images. The workflow's option `kinds`
says which chains a run makes, `terms`, `people` or both: the tasks of a chain that is not named are no part of
the run, so a story gets its people with no list of terms, and the other way round.

The base gives `story`, the story's folder, `content/<story>/`. What a book does its own way it overrides: the
class of its entries (`entries_kind`, for its check command and its fingerprints), how a reviewer's change of a
producer's work is typed (`content_types`, `accepts_change`), and what a reviewer's signal names (`review_files`).

Each task's signal names two files of instructions: `instructions`, the one of this package that every book
shares, and `book_instructions`, the one the book keeps beside its own task, where it has one. The book's comes
first where the two differ."""

import inspect
from pathlib import Path

from winslow import Producer, Reviewer, Task
from winslow.exceptions import ReviewCycleError
from winslow.review import ReviewState
from winslow.task.context import get_log_context

from . import AGENTS, people, retire
from .constraints import PeopleNamed, PeoplePicked, StoryFinished, TermsPicked
from .disk import first, read_yaml, tally
from .glossary import PER_PAGE, Entries, EntryImages, Terms, entries_dir, names, names_file, names_text, root
from .people import PeopleNames, PersonEntries, PersonImages

# the book's own rules for the glossary, from the book's folder, read after the shared ones
BOOK_RULES = "agents/glossary.md"
# and for the people of a glossary: a person's entry tells a life, which a term's entry must not
BOOK_PEOPLE_RULES = "agents/people.md"
TERMS, PEOPLE = "terms", "people"


def shown(path, story):
    """A path as a signal names it: from the book's folder where it lies inside, in full where it does not."""
    path, book = Path(path).resolve(), root(story).resolve()
    return str(path.relative_to(book)) if path.is_relative_to(book) else str(path)


def instructions(task, name):
    """What every signal of a glossary task names: the shared instructions of the task and the shared rules, then
    the book's own of each where it has them."""
    story = task.story
    own = getattr(task, "instructions", None)
    # a task of the people names the people's rules, and never the terms': those say a person gets no entry
    shared, book = (("people.md", BOOK_PEOPLE_RULES) if getattr(task, "part", TERMS) == PEOPLE
                    else ("glossary.md", BOOK_RULES))
    return {"instructions": shown(AGENTS / name, story), "rules": shown(AGENTS / shared, story),
            **({"book_instructions": own} if own else {}),
            **({"book_rules": book} if (root(story) / book).is_file() else {})}


def files(task):
    """The files of a story's glossary, as a signal names them."""
    story = task.story
    return {"list": shown(Terms(story).file, story), "entries": shown(entries_dir(story), story),
            "pages": shown(story / "pages", story)}


def people_files(task):
    """The files of a story's people, as a signal names them."""
    story, named = task.story, PeopleNames(task.story)
    return {"list": shown(named.people.file, story), "names": shown(named.file, story),
            "entries": shown(entries_dir(story), story), "pages": shown(story / "pages", story)}


def session():
    """The id of the session that checks or runs a task now, or None outside one. A note of sozluk.retire is
    bound to it: what one session noted, another never acts on."""
    context = get_log_context()
    return context.session_id if context else None


def say(task, line):
    """A line of a retire, in the log of the task and on the run's output, at the moment it happens."""
    task.logger.warning(line)
    print(line, flush=True)


def drop_old_note(task):
    """A note of an earlier session is dropped before anything reads or writes the note, with its line."""
    for line in retire.drop_old(task.story, session()):
        say(task, line)


def review_passed(reviewer):
    """True when the reviewer passed each producer it reviews, as the work stands now."""
    try:
        states = reviewer.review_states()
    except ReviewCycleError:
        return False
    return bool(states) and all(review.state is ReviewState.PASSED for review in states)


class Part:
    """A task of one of the two chains of a glossary, the terms or the people. Declared before Winslow's Task.

    The workflow's option `kinds` names the chains of a run: the tasks of a chain it does not name are no part
    of that run, so a story gets its people with no list of terms, and the other way round. A workflow with no
    such option runs both."""

    part = TERMS

    def in_run(self, part):
        """True where the tasks of a chain are part of this run."""
        named = getattr(self.workflow_config, "kinds", None)
        if not named:
            return True
        return part in (named.replace(",", " ").split() if isinstance(named, str) else list(named))

    def is_eligible(self):
        return super().is_eligible() and self.in_run(self.part)

    def list_file(self):
        """The list the task's chain works from."""
        return Terms(self.story).file

    def nothing_to_review(self):
        """False for every task but a reviewer that rests (Rests)."""
        return False

    def nothing_listed(self):
        """True where the chain's list is written and empty: a story may need no term, and rest on no one person.
        Each later task of the chain is then complete as it stands, and starts no agent for a file of nothing."""
        file = self.list_file()
        data, problem = read_yaml(file) if file.is_file() else (None, None)
        return not problem and isinstance(data, list) and not data

    def review_passed(self, reviewer):
        """True when the reviewer passed its producers. A book whose reviews hold more gives its own."""
        return review_passed(reviewer)

    def block_until_reviewed(self, what):
        # A dependency of Winslow holds back a run alone. So the order of the chain is a gate, read from the
        # reviews as they stand now.
        waiting = [t for t in self.dependent_tasks if isinstance(t, Reviewer) and not t.nothing_to_review()
                   and not self.review_passed(t)]
        self.block_if(waiting, f"waits for the review of {what} to pass")


class Rests:
    """A reviewer that asks nobody where the list of its chain is empty: there is no entry, no name and no image
    to read. Declared before Winslow's Reviewer, whose check asks for a review of each producer it has a state
    of: so with an empty list it has none. The list itself has a reviewer that does read an empty list."""

    def nothing_to_review(self):
        return self.nothing_listed()

    def review_states(self):
        return [] if self.nothing_to_review() else super().review_states()


class BookTask(Task):
    """A base for a book that has none of its own: the story's folder, the book's own instructions of a task, and
    signals that name what the task's agent works on."""

    class Meta:
        abstract = True

    @property
    def story(self):
        """The story's folder, from the book's folder, where Winslow runs."""
        return Path.cwd() / "content" / self.workflow_config.story

    @property
    def instructions(self):
        """The book's own instructions of the task: the markdown file beside the task's source that has the task's
        name, `pick_terms.md` for `pick-terms`. Nothing where the book has none."""
        file = Path(inspect.getsourcefile(type(self))).with_name(f"{self.get_name().replace('-', '_')}.md")
        return shown(file, self.story) if file.is_file() else None

    def agent_context(self):
        return {}

    def _with_agent_context(self, context):
        try:
            own = self.agent_context()
        except Exception as error:  # noqa: BLE001 - a broken file never hides the status
            own = {"context_error": f"{type(error).__name__}: {error}"}
        return {**own, **(context or {})}

    def block(self, msg, context=None):
        super().block(msg, context=self._with_agent_context(context))

    def fail(self, msg, context=None):
        super().fail(msg, context=self._with_agent_context(context))

    def require_action(self, msg, context=None):
        super().require_action(msg, context=self._with_agent_context(context))


class PickTermsTask(Part, Task):
    """The terms of the story are picked: `.plan/glossary/terms.yaml` lists each with its id, its title, what it is,
    the one page that binds it and the word bound there."""

    class Meta:
        abstract = True

    groups = "glossary-picker"
    agent_name = "glossary-picker"
    checkability_constraints = StoryFinished

    @property
    def terms(self):
        return Terms(self.story)

    def agent_context(self):
        return {**instructions(self, "pick_terms.md"), **files(self), "most_on_a_page": PER_PAGE}

    def check(self):
        lacks = self.terms.lacks()
        if lacks:
            short = tally(lacks, (r"`[^`]*`", ""))
            self.require_action(f"the list of terms lacks: {short}", context={"lacks": first(lacks)})
        return True


class WriteEntriesTask(Part, Producer, Task):
    """The entries of the story's terms are written and their words bound: each term of the list has its entry
    folder in the book's glossary, with a title, sources and a text, the page of each binds its word, and the
    book's check passes. Its reviewer is the glossary reviewer."""

    class Meta:
        abstract = True

    groups = "glossary-writer"
    agent_name = "glossary-writer"
    checkability_constraints = (StoryFinished, TermsPicked)
    entries_kind = Entries

    @property
    def entries(self):
        return self.entries_kind(self.story)

    def review_fingerprint(self):
        return self.entries.fingerprint()

    def agent_context(self):
        return {**instructions(self, "write_entries.md"), **files(self)}

    def check(self):
        # The book's check runs once every entry and binding is there: before that it reports only what is missing.
        lacks = self.entries.lacks() or self.entries.check_lacks()
        if lacks:
            short = tally(lacks, (r"`[^`]*`", ""), (r"^(the book's check): .*$", r"\1"))
            self.require_action(f"the entries lack: {short}", context={"lacks": first(lacks)})
        return True


class FindEntryImagesTask(Part, Producer, Task):
    """The images of the story's entries are found: each placeholder an entry's text holds has an image folder of
    the book with its caption and credit, or `none`, in `.plan/glossary/images.yaml`. Its reviewer is the glossary
    reviewer."""

    class Meta:
        abstract = True

    groups = "glossary-image-finder"
    agent_name = "glossary-image-finder"
    checkability_constraints = (StoryFinished, TermsPicked)
    images_kind = EntryImages

    @property
    def images(self):
        return self.images_kind(self.story)

    def review_fingerprint(self):
        return self.images.fingerprint()

    def can_check(self):
        # The entries' texts hold the placeholders, so they stand first. A dependency holds back only a run.
        self.block_if(self.images.entries.lacks(), "the entries do not stand")
        return True

    def agent_context(self):
        images = self.images
        # only the placeholders the book's names do not hold yet: a shared entry's images are found once
        return {**instructions(self, "find_entry_images.md"), **files(self),
                "images": shown(images.file, self.story), "placeholders": images.asked()}

    def check(self):
        lacks = self.images.lacks()
        if lacks:
            short = tally(lacks, (r"(?<=placeholder) `[^`]*`|(?<=image) `[^`]*`|, not `[^`]*`|(?<=file) `[^`]*`", ""))
            self.require_action(f"the images of the entries lack: {short}", context={"lacks": first(lacks)})
        return True


class ReviewEntriesTask(Rests, Part, Reviewer, Task):
    """The entries, their bindings and their images are reviewed: each entry against its sources and the list of
    terms, each binding against its page, each image against its entry. It reviews the writer and the image finder,
    and fixes what it finds."""

    class Meta:
        abstract = True

    groups = "glossary-reviewer"
    agent_name = "glossary-reviewer"
    checkability_constraints = (StoryFinished, TermsPicked)

    def review_files(self):
        """What the signal names beside the glossary's files: the file the reviewer writes for each producer, in a
        book whose reviewers are told so. Nothing by default: Winslow's own signal names the round."""
        return {}

    def agent_context(self):
        return {**instructions(self, "review_entries.md"), **files(self), **self.review_files()}


class PlaceEntryImagesTask(Part, Task):
    """The book's names of entry images, `content/shared/glossary/images.yaml`, give each placeholder of the story's
    entries its image, once the entries and their images passed their review. kitap resolves a name of an entry
    through it, so no entry's text changes and no review opens again. Winslow writes it from the finder's list, and
    no agent does this work."""

    class Meta:
        abstract = True

    groups = "glossary-image-finder"
    agent_name = "glossary-image-finder"
    checkability_constraints = (StoryFinished, TermsPicked)
    images_kind = EntryImages

    @property
    def images(self):
        return self.images_kind(self.story)

    def can_check(self):
        self.block_until_reviewed("the entries")
        self.block_if(self.images.lacks(), "the images of the entries are not all listed")
        return True

    def agent_context(self):
        return {"images": shown(self.images.file, self.story), "names": shown(names_file(self.story), self.story)}

    def run(self):
        names_file(self.story).write_text(names_text(self.story, self.images.listed()))

    def check(self):
        listed, held = self.images.listed(), names(self.story)
        # Each name of the list is in the book's file. A name the file held before keeps its image there, also
        # where this list says another: that image passed a review, and a line is changed by hand.
        if any(name not in held for name in listed):
            return False
        left = self.images.standing()
        if left:
            self.require_action(f"{len(left)} placeholders stand in the entries that the list of images does not name",
                                context={"standing": left})
        return True


# The people ----------------------------------------------------------------------------------------------------------

class PeopleTask(Part):
    """What every task of the people has. Declared before the task it is built on. A book with its own reading
    of the names file, such as how it holds a quote against its source, names it as `names_kind`."""

    part = PEOPLE
    names_kind = PeopleNames

    @property
    def people_kind(self):
        return self.names_kind.people_kind

    def list_file(self):
        return self.people_kind(self.story).file

    def own_ids(self):
        """The ids of the entries this story made: an entry of another story is that story's."""
        return [str(p["id"]) for p in self.names_kind(self.story).read() if p.get("entry") == "new" and p.get("id")]


class PickPeopleTask(PeopleTask, Producer, Task):
    """The people of the story are picked: `.plan/glossary/people.yaml` lists five at most, each by the name the
    story writes, with who they are, what of the story rests on them, the one page that binds the name and the
    word bound there. Its reviewer reads the list alone, before any name is looked up."""

    class Meta:
        abstract = True

    groups = "people-picker"
    agent_name = "people-picker"
    checkability_constraints = StoryFinished

    @property
    def people(self):
        return self.people_kind(self.story)

    def review_fingerprint(self):
        return self.people.fingerprint()

    def agent_context(self):
        return {**instructions(self, "pick_people.md"), **people_files(self),
                "most_in_a_story": people.PER_STORY, "most_on_a_page": people.PER_PAGE}

    def check(self):
        lacks = self.people.lacks()
        if lacks:
            short = tally(lacks, (r"`[^`]*`", ""))
            self.require_action(f"the list of people lacks: {short}", context={"lacks": first(lacks)})
        return True


class ReviewPeopleListTask(PeopleTask, Reviewer, Task):
    """The list of people is reviewed, alone and first: each person is one the story rests on, a page that three
    people first act on keeps the two it needs most, and each answer for an earlier page holds against that
    page's text. A wrong pick found here costs no entry and no image."""

    class Meta:
        abstract = True

    groups = "people-reviewer"
    agent_name = "people-reviewer"
    checkability_constraints = StoryFinished

    def review_files(self):
        return {}

    def agent_context(self):
        return {**instructions(self, "review_people_list.md"), **people_files(self), **self.review_files()}


class NamePeopleTask(PeopleTask, Producer, Task):
    """The name of each picked person is settled from sources: `.plan/glossary/people-names.yaml` gives each
    their id, the title of their entry, their other names, their identifier, and whether the book has their
    entry already. It finds no name in another language: that is the translation's."""

    class Meta:
        abstract = True

    groups = "people-namer"
    agent_name = "people-namer"
    checkability_constraints = (StoryFinished, PeoplePicked)

    @property
    def names(self):
        return self.names_kind(self.story)

    def review_fingerprint(self):
        return self.names.fingerprint()

    def can_check(self):
        self.block_until_reviewed("the list of people")
        # Names that were settled in another checkout, whose fetched sources are not committed: a command
        # brings them back, and no namer is paid to find them again.
        names = self.names
        self.block_if(names.unfetched(), names.fetch_line())
        return True

    def agent_context(self):
        return {**instructions(self, "name_people.md"), **people_files(self)}

    def check(self):
        lacks = self.names.lacks()
        if lacks:
            short = tally(lacks, (r"`[^`]*`", ""), (r"Q[0-9]+", "Q…"))
            self.require_action(f"the names of the people lack: {short}", context={"lacks": first(lacks)})
        return True


class ReviewPeopleNamesTask(Rests, PeopleTask, Reviewer, Task):
    """The names are reviewed, alone and before anything is written: the title is what the works on the person
    head them as, the identifier is this person's and no namesake's, each existing entry is the same person,
    and each answer for a matching name holds."""

    class Meta:
        abstract = True

    groups = "people-name-reviewer"
    agent_name = "people-name-reviewer"
    checkability_constraints = (StoryFinished, PeoplePicked)

    def review_files(self):
        return {}

    def agent_context(self):
        return {**instructions(self, "review_people_names.md"), **people_files(self), **self.review_files()}


class WritePeopleTask(PeopleTask, WriteEntriesTask):
    """The entries of the story's new people are written and each person's name is bound: a folder of the book's
    glossary with `kind: person`, the fixed line, sources and a text, the page of each binds the name, and the
    book's check passes. It starts once the names passed their review, and once the work on the story's terms
    is done: until then an agent of the terms may still change a page's text, and two agents never write one
    file."""

    class Meta:
        abstract = True

    groups = "people-writer"
    agent_name = "people-writer"
    checkability_constraints = (StoryFinished, PeoplePicked, PeopleNamed)
    entries_kind = PersonEntries
    # the images of the story's terms, which the gate reads: a book with its own kind names it
    term_images_kind = EntryImages

    def terms_in_the_way(self):
        """Why the terms of the story still hold the people back, as a line, or None. While an agent of the
        terms may write into a page's text, the people's writer keeps out of that file.

        It reads the whole chain of the terms from the disk, and not one file: a file that is not written yet
        reads as "nothing waits". Where the terms are part of the run they are done first, whatever stands.
        Where they are not, a story with no list of terms has no agent of the terms, and one with a list has its
        terms finished: the list whole, the entries and their images there, and each image placed, which
        Winslow does only after the terms' review passed."""
        terms = Terms(self.story)
        if not terms.file.is_file():
            return ("the terms of the story are picked first: this run makes them too" if self.in_run(TERMS)
                    else None)
        images = self.term_images_kind(self.story)
        if terms.lacks() or images.entries.lacks() or images.lacks() or images.standing() \
                or any(name not in names(self.story) for name in images.listed()):
            return "the glossary of the story's terms is finished first: its entries, their review and its images"
        return None

    def can_check(self):
        # the names' review, and the terms' review too where the terms are part of this run
        self.block_until_reviewed("the names of the people, and of the story's terms")
        line = self.terms_in_the_way()
        self.block_if(line, line)
        # The book's check reads every language's text of an entry. A translation of a text the writer has
        # written again may fail it, and no writer may change a translation: so the check waits until Winslow
        # took each of them away (RetirePeopleTranslationsTask), and asks nobody meanwhile.
        drop_old_note(self)
        old = retire.outdated(self.story, session(), self.own_ids())
        self.block_if(old, f"{len(old)} translations of entries that were written again are taken away first: "
                           "retire-people-translations does it")
        # A failed review asks the writer before `check` is reached, and an open review has the reviewer at
        # work, who may put a word of an entry right: the English is noted here as it stands. A note of an
        # earlier run is dropped by the retire task and never read here.
        if self.get_review_failures() or self.review_open():
            retire.note(self.story, session(), self.own_ids())
        return True

    def review_open(self):
        """True while a reviewer of the entries has not passed them as they stand."""
        try:
            return any(review.state is not ReviewState.PASSED for review in self.review_states())
        except ReviewCycleError:
            return True

    def agent_context(self):
        return {**instructions(self, "write_people.md"), **people_files(self)}

    def check(self):
        lacks = self.entries.lacks() or self.entries.check_lacks()
        if lacks:
            short = tally(lacks, (r"`[^`]*`", ""), (r"^(the book's check): .*$", r"\1"),
                          (r"\[[^\]]*\]\(#[^)]*\)", "a binding"))
            # The writer is asked: the English of this story's entries is noted as it stands, so that what
            # the writer then writes again can be told from every other change (sozluk.retire).
            retire.note(self.story, session(), self.own_ids())
            self.require_action(f"the people's entries lack: {short}", context={"lacks": first(lacks)})
        if not self.review_open():
            # nobody is asked for work on the entries any more
            retire.clear(self.story)
        return True


class FindPersonImagesTask(PeopleTask, FindEntryImagesTask):
    """The images of the story's new people are found: each placeholder a person's text holds has an image folder
    of the book with its caption and credit, or `none`, in `.plan/glossary/people-images.yaml`. A person the
    book has already is asked for nothing."""

    class Meta:
        abstract = True

    groups = "people-image-finder"
    agent_name = "people-image-finder"
    checkability_constraints = (StoryFinished, PeoplePicked, PeopleNamed)
    images_kind = PersonImages

    def can_check(self):
        self.block_if(self.images.entries.lacks(), "the people's entries do not stand")
        return True

    def review_fingerprint(self):
        return self.images.fingerprint()

    def agent_context(self):
        images = self.images
        return {**instructions(self, "find_person_images.md"), **people_files(self),
                "images": shown(images.file, self.story), "placeholders": images.asked()}

    def check(self):
        lacks = self.images.lacks()
        if lacks:
            short = tally(lacks, (r"(?<=placeholder) `[^`]*`|(?<=image) `[^`]*`|, not `[^`]*`|(?<=file) `[^`]*`", ""))
            self.require_action(f"the images of the people lack: {short}", context={"lacks": first(lacks)})
        return True


class ReviewPeopleTask(Rests, PeopleTask, Reviewer, Task):
    """The people's entries, their bindings and their images are reviewed: each entry against its sources, each
    binding against its page, each image against its person. It reviews the people's writer and their image
    finder, and fixes what it finds. Who the people are and what each is called was settled before it: it takes
    nobody off the list."""

    class Meta:
        abstract = True

    groups = "people-reviewer"
    agent_name = "people-reviewer"
    checkability_constraints = (StoryFinished, PeoplePicked, PeopleNamed)

    def review_files(self):
        return {}

    def agent_context(self):
        return {**instructions(self, "review_people.md"), **people_files(self), **self.review_files()}


class PlacePersonImagesTask(PeopleTask, PlaceEntryImagesTask):
    """The book's names of entry images give each placeholder of the story's new people its image, once the
    people's entries and images passed their review. Winslow writes it from the finder's list, after the names
    of the terms: both write the one file. A name the file holds keeps its image."""

    class Meta:
        abstract = True

    groups = "people-image-finder"
    agent_name = "people-image-finder"
    checkability_constraints = (StoryFinished, PeoplePicked, PeopleNamed)
    images_kind = PersonImages

    def can_check(self):
        self.block_until_reviewed("the people's entries")
        self.block_if(self.images.lacks(), "the images of the people are not all listed")
        return True

    def placed(self):
        # with the name of each person whose text shows no image: a second story reads the review from it
        return {**dict.fromkeys(self.images.bare(), "none"), **self.images.listed()}

    def run(self):
        # A `none` that stood for "no image was asked for" gives way to what the finder found since.
        listed = self.images.listed()
        reopened = [name for name, image in names(self.story).items()
                    if image == "none" and listed.get(name, "none") != "none"]
        names_file(self.story).write_text(names_text(self.story, self.placed(), reopened))

    def check(self):
        held = names(self.story)
        return super().check() and all(name in held and (held[name] != "none" or image == "none")
                                       for name, image in self.placed().items())


class RetirePeopleTranslationsTask(PeopleTask, Task):
    """The translations of an entry whose English the people's writer or reviewer changed are taken away, in
    every language. Winslow does it itself, and no agent. What is retired, and how, is in sozluk.retire: only
    an entry of this story whose English differs from the note of this session, never from a note of an earlier
    run, never without a copy, and each file named in a line of the run.

    It runs between the writer's work and the writer's check, and not after the review: the book's check reads
    every language's text of an entry, and an old translation can fail it for a fault no writer may put right.
    So the writer's task waits while one stands (WritePeopleTask.can_check), and this task depends on the
    names' review alone.

    A language then shows the entry in English until a run of the translation writes it: also where a run
    stops between the two, and also a language that only another story's run makes. The lines name each
    language, so the owner knows which runs are owed."""

    class Meta:
        abstract = True

    name = "retire-people-translations"
    groups = "people-writer"
    agent_name = "people-writer"
    checkability_constraints = (StoryFinished, PeoplePicked, PeopleNamed)

    def can_check(self):
        # While the names are open the writer is not at work, and the list of this story's entries may change.
        self.block_until_reviewed("the names of the people")
        return True

    def run(self):
        retire.retire(self.story, session(), self.own_ids(), say=lambda line: say(self, line))

    def check(self):
        drop_old_note(self)
        return not retire.outdated(self.story, session(), self.own_ids())

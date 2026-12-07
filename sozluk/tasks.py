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

from . import AGENTS
from .constraints import StoryFinished, TermsPicked
from .disk import first, tally
from .glossary import PER_PAGE, Entries, EntryImages, Terms, entries_dir, names, names_file, names_text, root

# the book's own rules for the glossary, from the book's folder, read after the shared ones
BOOK_RULES = "agents/glossary.md"


def shown(path, story):
    """A path as a signal names it: from the book's folder where it lies inside, in full where it does not."""
    path, book = Path(path).resolve(), root(story).resolve()
    return str(path.relative_to(book)) if path.is_relative_to(book) else str(path)


def instructions(task, name):
    """What every signal of a glossary task names: the shared instructions of the task and the shared rules, then
    the book's own of each where it has them."""
    story = task.story
    own = getattr(task, "instructions", None)
    rules = root(story) / BOOK_RULES
    return {"instructions": shown(AGENTS / name, story), "rules": shown(AGENTS / "glossary.md", story),
            **({"book_instructions": own} if own else {}),
            **({"book_rules": BOOK_RULES} if rules.is_file() else {})}


def files(task):
    """The files of a story's glossary, as a signal names them."""
    story = task.story
    return {"list": shown(Terms(story).file, story), "entries": shown(entries_dir(story), story),
            "pages": shown(story / "pages", story)}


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


class PickTermsTask(Task):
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


class WriteEntriesTask(Producer, Task):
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


class FindEntryImagesTask(Producer, Task):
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
        return {**instructions(self, "find_entry_images.md"), **files(self),
                "images": shown(images.file, self.story), "placeholders": images.placeholders()}

    def check(self):
        lacks = self.images.lacks()
        if lacks:
            short = tally(lacks, (r"(?<=placeholder) `[^`]*`|(?<=image) `[^`]*`|, not `[^`]*`|(?<=file) `[^`]*`", ""))
            self.require_action(f"the images of the entries lack: {short}", context={"lacks": first(lacks)})
        return True


class ReviewEntriesTask(Reviewer, Task):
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


class PlaceEntryImagesTask(Task):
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

    def review_passed(self, reviewer):
        """True when the reviewer passed each producer it reviews, as the work stands now."""
        try:
            states = reviewer.review_states()
        except ReviewCycleError:
            return False
        return bool(states) and all(review.state is ReviewState.PASSED for review in states)

    def can_check(self):
        waiting = [t for t in self.dependent_tasks if not self.review_passed(t)]
        self.block_if(waiting, "waits for the review of the entries to pass")
        self.block_if(self.images.lacks(), "the images of the entries are not all listed")
        return True

    def agent_context(self):
        return {"images": shown(self.images.file, self.story), "names": shown(names_file(self.story), self.story)}

    def run(self):
        names_file(self.story).write_text(names_text(self.story, self.images.listed()))

    def check(self):
        listed, held = self.images.listed(), names(self.story)
        if any(held.get(name) != image for name, image in listed.items()):
            return False
        left = self.images.standing()
        if left:
            self.require_action(f"{len(left)} placeholders stand in the entries that the list of images does not name",
                                context={"standing": left})
        return True

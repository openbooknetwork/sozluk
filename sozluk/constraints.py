"""The rules that two or more tasks of the glossary share."""

from winslow import Constraint

from .glossary import Terms, unwritten
from .people import People, PeopleNames


class StoryFinished(Constraint):
    """Every page of the story has its text: the glossary is made of a finished story, and no task of it stands in
    for a task that builds one."""

    def apply(self, task):
        pages = unwritten(task.story)
        self.reject_if(pages, f"{len(pages)} pages of the story have no text: the glossary waits for the story")
        return True


class TermsPicked(Constraint):
    """The picker's list is whole, so the tasks that work from it read every term."""

    def apply(self, task):
        lacks = Terms(task.story).lacks()
        self.reject_if(lacks, f"the list of terms lacks {len(lacks)} things")
        return True


class PeoplePicked(Constraint):
    """The picker's list of people is whole, so the tasks that work from it read every person. A task gives the
    class of its list where a book has its own (`people_kind`)."""

    def apply(self, task):
        lacks = getattr(task, "people_kind", People)(task.story).lacks()
        self.reject_if(lacks, f"the list of people lacks {len(lacks)} things")
        return True


class PeopleNamed(Constraint):
    """The names of the picked people are settled, so the tasks that work from them know each person's id and
    title."""

    def apply(self, task):
        lacks = getattr(task, "names_kind", PeopleNames)(task.story).lacks()
        self.reject_if(lacks, f"the names of the people lack {len(lacks)} things")
        return True

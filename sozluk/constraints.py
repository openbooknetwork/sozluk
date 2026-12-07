"""The rules that two or more tasks of the glossary share."""

from winslow import Constraint

from .glossary import Terms, unwritten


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

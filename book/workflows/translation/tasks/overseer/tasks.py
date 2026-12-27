"""The tasks Winslow does itself. They name the overseer because a task names an agent; none of them ever asks
for one. A book whose other workflows start from a base of its own names that base in the place of BookTask."""

from lisan import tasks
from lisan.tasks import BookTask
from sozluk import translation

from ..base import Entries, Pages, Run


class ReadBudget(Run, tasks.ReadBudgetTask, BookTask):
    pass


class TranslatePagesCloudflare(Pages, tasks.TranslatePagesCloudflareTask, BookTask):
    dependencies = ReadBudget


class TranslateEntriesCloudflare(Entries, translation.TranslateEntriesCloudflareTask, BookTask):
    # after the pages of the language: the stop reads the next text of a run in that order
    dependencies = (ReadBudget, TranslatePagesCloudflare, "FindEntryTerms")


class ListLanguage(Run, tasks.ListLanguageTask, BookTask):
    dependencies = (TranslatePagesCloudflare, TranslateEntriesCloudflare)


class CheckTranslation(Run, tasks.CheckTranslationTask, BookTask):
    dependencies = ("ReviewTranslation", "ReviewEntriesTranslation")


class Stamp(Run, tasks.StampTask, BookTask):
    # kitap stamps the story and every entry it shows in one run: so the one stamp waits for both reviews
    dependencies = ("ReviewTranslation", "ReviewEntriesTranslation", CheckTranslation)

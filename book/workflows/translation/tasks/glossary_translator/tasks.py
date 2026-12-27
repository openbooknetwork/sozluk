"""The tasks of the glossary translator, one each for a language: sozluk's, on this book's base. Which of the two
exists in a run follows from who writes the texts. Neither exists while the story has no list of terms."""

from lisan.tasks import BookTask
from sozluk import translation

from ..base import Entries


class TranslateEntriesClaude(Entries, translation.TranslateEntriesClaudeTask, BookTask):
    dependencies = ("ListLanguage",)


class FinishEntriesClaude(Entries, translation.FinishEntriesClaudeTask, BookTask):
    dependencies = ("TranslateEntriesCloudflare", "ListLanguage")

"""The task of the glossary's name finder, one for a language: sozluk's, on this book's base. It finds the term a
language uses for each entry of the run, before any entry is drafted or translated, with either source of the
texts. It is no task of a run while the story has no list of terms."""

from lisan.tasks import BookTask
from sozluk import translation

from ..base import Entries


class FindEntryTerms(Entries, translation.FindEntryTermsTask, BookTask):
    # With a model as the source it waits for the day's figure. With an agent that task is no part of the run.
    dependencies = ("ReadBudget",)

"""The task of the glossary's translation reviewer, one for a language: sozluk's, on this book's base. It reviews
whatever wrote the entries of the language, and the words bound in the translated pages."""

from lisan.tasks import BookTask
from sozluk import translation

from ..base import Entries


class ReviewEntriesTranslation(Entries, translation.ReviewEntriesTranslationTask, BookTask):
    # the finder of the terms is one more producer of this review: the reviewer reads each term's sources
    dependencies = ("FindEntryTerms", "TranslateEntriesClaude", "TranslateEntriesCloudflare", "FinishEntriesClaude")

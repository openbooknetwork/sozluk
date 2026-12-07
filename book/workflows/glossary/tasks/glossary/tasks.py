"""The tasks of the glossary, each sozluk's own on this book's base (sozluk.tasks). A book whose other workflows
start from a base of its own names that base in the place of BookTask."""

from sozluk import tasks
from sozluk.tasks import BookTask


class PickTerms(tasks.PickTermsTask, BookTask):
    pass


class WriteEntries(tasks.WriteEntriesTask, BookTask):
    dependencies = PickTerms


class FindEntryImages(tasks.FindEntryImagesTask, BookTask):
    dependencies = WriteEntries


class ReviewEntries(tasks.ReviewEntriesTask, BookTask):
    dependencies = (WriteEntries, FindEntryImages)


class PlaceEntryImages(tasks.PlaceEntryImagesTask, BookTask):
    dependencies = ReviewEntries

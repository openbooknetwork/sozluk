"""The tasks of the people of a glossary, each sozluk's own on this book's base (sozluk.tasks). A dependency holds
back a run alone, so the order of the chain is in the gates of sozluk's tasks: each waits for the review before
it to pass, as the work stands."""

from sozluk import tasks
from sozluk.tasks import BookTask

from ..glossary.tasks import PlaceEntryImages, ReviewEntries


class PickPeople(tasks.PickPeopleTask, BookTask):
    pass


class ReviewPeopleList(tasks.ReviewPeopleListTask, BookTask):
    dependencies = PickPeople


class NamePeople(tasks.NamePeopleTask, BookTask):
    dependencies = ReviewPeopleList


class ReviewPeopleNames(tasks.ReviewPeopleNamesTask, BookTask):
    dependencies = NamePeople


class RetirePeopleTranslations(tasks.RetirePeopleTranslationsTask, BookTask):
    # no dependency on the writer or its review: it runs between the writer's work and the writer's check
    dependencies = ReviewPeopleNames


class WritePeople(tasks.WritePeopleTask, BookTask):
    # After the terms, where a run makes both: until the terms' review passed and their images are placed, an
    # agent of the terms may change a page's text. The gate reads the terms' review from this dependency. The
    # terms' writer is no dependency here or of the review below: Winslow would take it as a producer to review.
    dependencies = (ReviewPeopleNames, ReviewEntries, PlaceEntryImages)


class FindPersonImages(tasks.FindPersonImagesTask, BookTask):
    dependencies = WritePeople


class ReviewPeople(tasks.ReviewPeopleTask, BookTask):
    dependencies = (WritePeople, FindPersonImages)


class PlacePersonImages(tasks.PlacePersonImagesTask, BookTask):
    # both tasks write the book's one file of names, so this one runs after the terms'
    dependencies = (ReviewPeople, PlaceEntryImages)

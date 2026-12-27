"""The units of a run, and which of them a task works on. A book with a unit of its own, for its rules, its name
forms or its command, names it here in the place of lisan's or sozluk's."""

from lisan.pages import StoryPages
from sozluk.translation import GlossaryEntries


class Run:
    """Declared before the task of lisan or sozluk. The budget, the listing of a language, kitap's check and
    the stamp are one for the run, and work on both units."""

    unit_kinds = (StoryPages, GlossaryEntries)


class Pages(Run):
    own_kinds = (StoryPages,)


class Entries(Run):
    own_kinds = (GlossaryEntries,)

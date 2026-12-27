"""`python -m sozluk agents` prints the folder of the instructions every book shares, for an agent that is
dispatched outside a Winslow task and so has no signal to name them.

`python -m sozluk held <story> <lang> [<lang> ...]`, from a book's folder, lists the entries of the story's glossary
that a translation into each language would hold back, with the reason: an entry whose term is not found yet. It
reads files alone.

`python -m sozluk people <story>`, from a book's folder, prints the people of the story as their names are
settled: each with the story's name, the title, the id, why, the page, new or existing, and each answer for an
earlier page and for a matching name. It reads files alone, for an overseer's report."""

import sys
from pathlib import Path

from . import AGENTS


def held(story, languages, root=None, out=print):
    from .translation import GlossaryEntries
    unit = GlossaryEntries(root or Path.cwd(), story)
    for lang in languages:
        reasons = list(unit.held(lang).values())
        out(f"{lang}: {len(reasons)} of {len(unit.texts())} entries are held back")
        for reason in reasons:
            out(f"  {reason}")


def people(story, root=None, out=print):
    from .people import PeopleNames
    named = PeopleNames((root or Path.cwd()) / "content" / story)
    if not named.file.is_file():
        raise ValueError(f"the names of the people of {story} are not settled yet: {named.name} is not written")
    for line in named.table():
        out(line)


def main():
    args = sys.argv[1:]
    if args == ["agents"]:
        print(AGENTS)
    elif len(args) >= 3 and args[0] == "held":
        try:
            held(args[1], args[2:])
        except (LookupError, ValueError) as error:
            sys.exit(str(error))
    elif len(args) == 2 and args[0] == "people":
        try:
            people(args[1])
        except (LookupError, ValueError) as error:
            sys.exit(str(error))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

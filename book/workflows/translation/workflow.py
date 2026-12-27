"""The translation of a story, as a Winslow workflow. It is run on a story that is finished, on a branch of its
own, and makes a first translation: an update of a language that is stamped stays a person's dispatch.

It translates the story's pages and the entries of its glossary in one run, with one budget, one stop and one
stamp: this copy takes the place of lisan's `book/workflows/translation/` in a book that has a glossary. The
glossary's tasks are no part of a run while the story has no `.plan/glossary/terms.yaml`.

From the root of the repository, with the Winslow server running:

    uv run python launcher.py translation <story> --source cloudflare --languages tr de

The source and the languages are typed for each run. Neither has a default: which source writes a language is
its owner's decision each time.
"""

from winslow import ConfigOption, Workflow


class Translation(Workflow):
    story = ConfigOption(identifier=True, help_text="The story's folder name.")
    # No identifier, here and below: a later session of the story reads the same folder of reviews, whatever
    # source and languages it names.
    source = ConfigOption(required=True, choices=["claude", "cloudflare"],
                          help_text="Who writes the texts: an agent, or a model of Cloudflare under the day's budget.")
    languages = ConfigOption(required=True, multiselect=True,
                             help_text="The languages of this run, in the order they are worked on.")
    into_stamped = ConfigOption(action="store_true", default=False,
                                help_text="A model may draft a missing text of a language that has stamps.")

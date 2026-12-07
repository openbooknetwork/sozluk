"""The glossary of a story, as a Winslow workflow. It is run on a story that is finished, and changes nothing that
made the story: it adds entries to the book's glossary and binds a word of a text to each.

From the root of the repository:

    uv run winslow run --mode headless --workflow glossary --story <story>
"""

from winslow import ConfigOption, Workflow


class Glossary(Workflow):
    story = ConfigOption(identifier=True, help_text="The story's folder name.")

"""The glossary of one story, as it stands on the disk. Every path is read from the story's folder,
`content/<story>/`, so the book's own folders are found from it.

- The picker's list, `content/<story>/.plan/glossary/terms.yaml`: the terms of the story, each with the one page
  that binds it and the word bound there.

      - id: corvus
        title: Corvus
        what: the boarding bridge of a Roman warship
        page: mylae
        word: corvus
        entry: new            # new, or existing for an entry the book already has

- The writer's work: an entry folder of the book for each term, `content/shared/glossary/<id>/`, with one image
  named in its text, and the word bound in the page's text, `[corvus](#corvus)`.
- The image finder's list, `.plan/glossary/images.yaml`, and the book's names of entry images,
  `content/shared/glossary/images.yaml`, which Winslow writes from it.

      - placeholder: corvus-model     # the name an entry's text holds as `@image corvus-model`
        image: corvus-reconstruction  # an image folder of the book, or none

kitap holds the same limits in its build (src/sozluk.mjs): three bound words on a page at most, an entry bound once
on a page, and on one page of a story."""

import json
import re

from .cleantext import clean
from .disk import digest, load, read_yaml, run, written

ID = re.compile(r"[a-z0-9][a-z0-9-]*\Z")
BINDING = re.compile(r"\[([^\]]+)\]\(#([^)\s]+)\)")
# any other link of a text, such as a link to a marker of a map: a word inside one cannot be bound
OTHER_LINK = re.compile(r"\[[^\]]+\]\((?!#)[^)\s]+\)")
IMAGE = re.compile(r"^\s*@image\s+([\w-]+)", re.M)
PER_PAGE = 3
FIELDS = ("id", "title", "what", "page", "word", "entry")
IMAGE_PARTS = ("caption", "credit", "file")
# the language a story is written in, whose texts bind the words and whose entries are reviewed
LANGUAGE = "en"


def root(story):
    """The book's folder, which holds `content/`."""
    return story.parents[1]


def entries_dir(story):
    """The book's glossary: one folder for each entry, which every story of the book may bind."""
    return story.parent / "shared" / "glossary"


def names_file(story):
    """The book's names of entry images."""
    return entries_dir(story) / "images.yaml"


def pages(story):
    """The folder of each page of the story, by its id: the folder's name without its number."""
    folders = sorted(f.parent for f in (story / "pages").rglob("page.yaml")) if (story / "pages").is_dir() else []
    return {re.sub(r"^\d+-", "", folder.name): folder for folder in folders}


def text_of(folder):
    """The text of a page or of an entry in the story's language."""
    return folder / "text" / f"{LANGUAGE}.md"


def unwritten(story):
    """The ids of the pages of the story that have no text: none in a finished story."""
    return [id for id, folder in pages(story).items() if not written(text_of(folder))]


def bindings(text):
    """The words a text binds, in order: (word, entry id)."""
    return [(m.group(1), m.group(2)) for m in BINDING.finditer(text)]


def image_folders(story):
    """Each image folder of the story and of the book, by its id."""
    roots = [story / "shared" / "images", story.parent / "shared" / "images"]
    return {f.parent.name: f.parent for root in roots if root.is_dir() for f in root.rglob("image.yaml")}


class Terms:
    """The picker's list. It holds no state: every answer is read from the story's folder."""

    def __init__(self, story):
        self.story = story
        self.file = story / ".plan" / "glossary" / "terms.yaml"

    def read(self):
        """The terms of the list that are mappings, or nothing where the file is missing or is no list."""
        data = load(self.file)
        return [t for t in data if isinstance(t, dict)] if isinstance(data, list) else []

    def ids(self):
        return [str(t.get("id")) for t in self.read() if t.get("id")]

    def lacks(self):
        """What the list lacks, a line each."""
        if not self.file.is_file():
            return [".plan/glossary/terms.yaml is not written"]
        data, problem = read_yaml(self.file)
        if problem or not isinstance(data, list):
            return [f".plan/glossary/terms.yaml as a list{f', not: {problem}' if problem else ''}"]
        found, held, lacks, seen, on_page = pages(self.story), entries_dir(self.story), [], set(), {}
        for number, term in enumerate(data, 1):
            if not isinstance(term, dict):
                lacks.append(f"the entry {number} of the list: a mapping")
                continue
            id = str(term.get("id") or "")
            name = f"the term `{id}`" if id else f"the entry {number} of the list"
            lacks += [f"{name}: its `{field}`" for field in FIELDS if not term.get(field)]
            if id and not ID.match(id):
                lacks.append(f"{name}: an id of lowercase letters, digits and dashes")
            if id in seen:
                lacks.append(f"{name}: one entry in the list, since an entry is bound on one page of a story")
            seen.add(id)
            kind = term.get("entry")
            if kind and kind not in ("new", "existing"):
                lacks.append(f"{name}: `entry` as new or existing, not `{kind}`")
            if kind == "existing" and not (held / id / "entry.yaml").is_file():
                lacks.append(f"{name}: an entry folder of the book, content/shared/glossary/{id}/, or `entry: new`")
            page, word = str(term.get("page") or ""), str(term.get("word") or "")
            if not page or not word:
                continue
            if page not in found:
                lacks.append(f"{name}: a page of the story, not `{page}`")
                continue
            on_page.setdefault(page, []).append(id)
            text = text_of(found[page])
            prose = OTHER_LINK.sub(" ", clean(text.read_text())) if text.is_file() else ""
            if not re.search(rf"(?<!\w){re.escape(word)}(?!\w)", prose):
                lacks.append(f"{name}: a word the text of `{page}` writes outside any other link, not `{word}`")
        lacks += [f"the page `{page}`: {PER_PAGE} terms at most, not {len(ids)}: {', '.join(ids)}"
                  for page, ids in on_page.items() if len(ids) > PER_PAGE]
        return lacks


class Entries:
    """The writer's work: the entry of each term of the list, and the word of each bound in its page's text."""

    # The book's check of a story, run from the book's folder with the story's id after it. A book whose engine
    # wraps kitap names the engine's command.
    check = ("./node_modules/.bin/kitap", "check")
    # The fingerprint of a version of the work. A book that keeps snapshots gives its own (sozluk.disk.digest).
    digest = staticmethod(digest)

    def __init__(self, story):
        self.story, self.terms = story, Terms(story)

    def folders(self):
        """The entry folder of each term of the list, by its id."""
        held = entries_dir(self.story)
        return {id: held / id for id in self.terms.ids()}

    def bound(self):
        """What the text of each page binds, by the page's id: [word, entry id] of each binding. Only the pages
        that bind a word."""
        found = {}
        for id, folder in pages(self.story).items():
            text = text_of(folder)
            here = bindings(text.read_text()) if text.is_file() else []
            if here:
                found[id] = [list(pair) for pair in here]
        return found

    def fingerprint(self):
        """The fingerprint of the writer's work: the words the story's texts bind, and the entry.yaml and the text
        of each term's entry. An entry's images are the image finder's, and its translations the translator's."""
        paths = [path for folder in self.folders().values() for path in (folder / "entry.yaml", text_of(folder))]
        return self.digest({"bound": self.bound()}, paths)

    def lacks(self):
        """What the entries and the bindings lack, a line each."""
        lacks, bound, held = [], self.bound(), entries_dir(self.story)
        wanted = {}
        for term in self.terms.read():
            id, page, word = (str(term.get(key) or "") for key in ("id", "page", "word"))
            folder = held / id
            meta, problem = read_yaml(folder / "entry.yaml") if (folder / "entry.yaml").is_file() else (None, None)
            if not isinstance(meta, dict):
                lacks.append(f"the term `{id}`: its entry.yaml{f', which does not parse: {problem}' if problem else ''}")
            else:
                lacks += [f"the term `{id}`: its `{part}` in entry.yaml" for part in ("title", "sources")
                          if not meta.get(part)]
            if not written(text_of(folder)):
                lacks.append(f"the term `{id}`: its text, text/{LANGUAGE}.md")
            else:
                images = len(IMAGE.findall(text_of(folder).read_text()))
                if images != 1:
                    lacks.append(f"the term `{id}`: one image in its text, a line `@image <name>`, not {images}")
            wanted.setdefault(page, []).append([word, id])
            if [word, id] not in bound.get(page, []):
                lacks.append(f"the term `{id}`: the word `{word}` bound in the text of `{page}`, [{word}](#{id})")
        for page, here in bound.items():
            lacks += [f"the page `{page}`: [{word}](#{id}) is no term of the list on this page"
                      for word, id in here if [word, id] not in wanted.get(page, [])]
        return lacks

    def check_lacks(self):
        """What the book's check finds in the story now that its words are bound, a line each. An image that waits
        is the image finder's."""
        said, _ = run([*self.check, self.story.name], cwd=root(self.story))
        return [f"the book's check: {line}" for line in said if line.strip() and not line.startswith("waiting:")
                and line.strip() != "ok"]


class EntryImages:
    """The images of the story's entries, as the glossary's image finder lists them: `.plan/glossary/images.yaml`.
    A placeholder is a name an entry's text holds as `@image <name>` that is no image folder's id."""

    entries_kind = Entries
    digest = staticmethod(digest)

    def __init__(self, story):
        self.story, self.entries = story, self.entries_kind(story)
        self.file = story / ".plan" / "glossary" / "images.yaml"

    @property
    def name(self):
        """The list's file as a message names it, from the story's folder."""
        return str(self.file.relative_to(self.story))

    def found(self):
        """Every image name the texts of the story's entries hold, placeholder or image id."""
        found = []
        for folder in self.entries.folders().values():
            text = text_of(folder)
            found += IMAGE.findall(text.read_text()) if text.is_file() else []
        return found

    def placeholders(self):
        held = image_folders(self.story)
        return list(dict.fromkeys(name for name in self.found() if name not in held))

    def standing(self):
        """The placeholders the book's names give no image yet: nothing once the images are placed."""
        named = names(self.story)
        return [name for name in self.placeholders() if name not in named]

    def listed(self):
        """The image of each placeholder the list gives one, or `none`, by the placeholder's name."""
        data = load(self.file)
        return {str(e["placeholder"]): str(e.get("image") or "none") for e in data or []
                if isinstance(e, dict) and e.get("placeholder")}

    def fingerprint(self):
        """The fingerprint of the finder's work: the list and each image folder it names."""
        held = image_folders(self.story)
        named = [image for image in dict.fromkeys(self.listed().values()) if image in held]
        return self.digest(paths=[self.file, *(held[image] for image in named)])

    def lacks(self):
        """What the list of images lacks, a line each: nothing where every placeholder has its image or `none`,
        and each image folder its caption, credit and file."""
        if not self.file.is_file():
            return [f"{self.name} is not written"]
        data, problem = read_yaml(self.file)
        if problem or not isinstance(data, list):
            return [f"{self.name} as a list{f', not: {problem}' if problem else ''}"]
        listed, held = self.listed(), image_folders(self.story)
        lacks = [f"an entry for the placeholder `{name}`" for name in self.placeholders() if name not in listed]
        for name, image in listed.items():
            if image == "none":
                continue
            folder = held.get(image)
            if folder is None:
                lacks.append(f"the placeholder `{name}`: an image folder of its id, or `none`, not `{image}`")
                continue
            meta = load(folder / "image.yaml")
            meta = meta if isinstance(meta, dict) else {}
            lacks += [f"the image `{image}`: its `{part}` in image.yaml" for part in IMAGE_PARTS if not meta.get(part)]
            if meta.get("file") and not (folder / str(meta["file"])).is_file():
                lacks.append(f"the image `{image}`: its file `{meta['file']}`")
        return lacks


def names(story):
    """The book's names of entry images as they parse: each name and the id of its image folder, or `none`."""
    data = load(names_file(story))
    return {str(name): str(image) for name, image in data.items()} if isinstance(data, dict) else {}


def names_text(story, listed):
    """The book's names of entry images with a story's list put in, as the file is written: a name of another
    story's entries stays."""
    merged = {**names(story), **listed}
    head = ("# The image of each name an entry's text holds. Written by the task place-entry-images from a story's\n"
            "# .plan/glossary/images.yaml; change it there.\n")
    return head + "".join(f"{json.dumps(name)}: {json.dumps(image)}\n" for name, image in sorted(merged.items()))

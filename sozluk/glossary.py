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
on a page, and on one page of a story.

A story's texts may bind people too (sozluk.people). A person's binding is the people's work and no term's: the
terms' checks and fingerprints pass it by, and `theirs` says which binding that is."""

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


def kind_of(folder):
    """The kind an entry folder says it is, in its entry.yaml: `person`, or `term` for an entry that names no
    kind, as every entry did before the book had people. Read from the field and never from the id."""
    meta = load(folder / "entry.yaml")
    return "person" if isinstance(meta, dict) and meta.get("kind") == "person" else "term"


def people_names_file(story):
    """Where the names of a story's people are settled, each with the id of its entry (sozluk.people)."""
    return story / ".plan" / "glossary" / "people-names.yaml"


def people_ids(story):
    """The entry id of each person of the story, as the names file gives it. Nothing where the story has none."""
    data = load(people_names_file(story))
    found = [str(p["id"]) for p in data if isinstance(p, dict) and p.get("id")] if isinstance(data, list) else []
    return list(dict.fromkeys(found))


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

    def theirs(self):
        """The ids whose bindings are the people's work and none of this list's: each person of the story's names,
        and each id bound in the story whose entry folder says `kind: person`. A term of this list is never
        among them, whatever its folder says."""
        mine, held = set(self.terms.ids()), entries_dir(self.story)
        bound = {id for here in self.bound().values() for _, id in here}
        return ({*people_ids(self.story)} | {id for id in bound if kind_of(held / id) == "person"}) - mine

    def own_bound(self):
        """`bound` without the bindings of people: what the terms' writer answers for. A page that binds people
        alone is left out, so a story with terms alone reads here exactly as `bound` reads."""
        theirs = self.theirs()
        found = {page: [pair for pair in here if pair[1] not in theirs] for page, here in self.bound().items()}
        return {page: here for page, here in found.items() if here}

    def fingerprint(self):
        """The fingerprint of the writer's work: the words the story's texts bind to its terms, and the entry.yaml
        and the text of each term's entry. An entry's images are the image finder's, and its translations the
        translator's. A person's binding is no part of it: binding one must not open the terms' review again."""
        paths = [path for folder in self.folders().values() for path in (folder / "entry.yaml", text_of(folder))]
        return self.digest({"bound": self.own_bound()}, paths)

    def lacks(self):
        """What the entries and the bindings lack, a line each."""
        # a person's binding is the people's writer's to answer for (sozluk.people.PersonEntries)
        lacks, bound, held = [], self.own_bound(), entries_dir(self.story)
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
    # the list's file, in the story's `.plan/glossary/`
    list_name = "images.yaml"
    # The kinds of search a `none` names under `tried`, at least. None for a term's image. A person's finder
    # names three: its reviewer reads the list and never the finder's report, which goes to a log.
    tried = 0

    def __init__(self, story):
        self.story, self.entries = story, self.entries_kind(story)
        self.file = story / ".plan" / "glossary" / self.list_name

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

    def asked(self):
        """The placeholders this story's finder is asked for: those the book's names give no image and no `none`
        yet. A name the book holds was found and reviewed, in this story or in the one that made the entry, so
        no second search is paid for it and no second story's list can take its place."""
        return self.standing()

    def rows(self):
        """The entries of the list as they are written, each a mapping with its placeholder."""
        data = load(self.file) if self.file.is_file() else None
        return [e for e in data or [] if isinstance(e, dict) and e.get("placeholder")]

    def listed(self):
        """The image of each placeholder the list gives one, or `none`, by the placeholder's name."""
        return {str(e["placeholder"]): str(e.get("image") or "none") for e in self.rows()}

    def fingerprint(self):
        """The fingerprint of the finder's work: the list and each image folder it names."""
        held = image_folders(self.story)
        named = [image for image in dict.fromkeys(self.listed().values()) if image in held]
        return self.digest(paths=[self.file, *(held[image] for image in named)])

    def lacks(self):
        """What the list of images lacks, a line each: nothing where every placeholder has its image or `none`,
        and each image folder its caption, credit and file."""
        if not self.file.is_file():
            # Nothing is asked for: the story has no entry, or each of its entries was made by another story and
            # has its images. No finder is started for a file of nothing.
            return [f"{self.name} is not written"] if self.asked() else []
        data, problem = read_yaml(self.file)
        if problem or not isinstance(data, list):
            return [f"{self.name} as a list{f', not: {problem}' if problem else ''}"]
        listed, held, shared = self.listed(), image_folders(self.story), self.story.parent / "shared" / "images"
        lacks = [f"an entry for the placeholder `{name}`" for name in self.asked() if name not in listed]
        for row in self.rows():
            name, moved = str(row["placeholder"]), row.get("moved")
            searches = row.get("tried") if isinstance(row.get("tried"), list) else []
            searches = [line for line in searches if isinstance(line, str) and line.strip()]
            if listed[name] == "none" and len(searches) < self.tried:
                lacks.append(f"the placeholder `{name}`: `none` takes what was tried, under `tried`: at least "
                             f"{self.tried} kinds of search, each a line, not {len(searches)}")
            if moved is not None and moved is not True:
                lacks.append(f"the placeholder `{name}`: `moved: true` for a picture the story held already, or "
                             "no such line")
        for name, image in listed.items():
            if image == "none":
                continue
            folder = held.get(image)
            if folder is None:
                lacks.append(f"the placeholder `{name}`: an image folder of its id, or `none`, not `{image}`")
                continue
            if not folder.is_relative_to(shared):
                # kitap shows an entry with the book's images alone: a story's own folder is unknown to it
                lacks.append(f"the placeholder `{name}`: the image `{image}` is a folder of the story, and an entry "
                             "shows the book's images alone: add the picture with the book's image command, "
                             "with the same source and no story, which moves that folder to "
                             "content/shared/images/ as it is")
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


def names_text(story, listed, reopened=()):
    """The book's names of entry images with a story's list put in, as the file is written: a name of another
    story's entries stays. A name the file holds keeps its image, whatever the list says: that image passed a
    review, and a second story that shares the entry must not write over it. A placed image is changed by hand,
    by taking its line out of the file. `reopened` are names whose line of the file gives way to the list: a
    `none` that no finder answered (PlacePersonImagesTask)."""
    merged = {**listed, **{name: image for name, image in names(story).items() if name not in reopened}}
    head = ("# The image of each name an entry's text holds. Written by the task place-entry-images from a story's\n"
            "# .plan/glossary/images.yaml; change it there.\n")
    return head + "".join(f"{json.dumps(name)}: {json.dumps(image)}\n" for name, image in sorted(merged.items()))

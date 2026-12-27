"""The translations of a person's entry whose English was written again are taken away.

A translation of such an entry is out of date from the moment its English changed. The book's check reads every
language's text of an entry, so an old translation can fail the writer's own check for a fault no writer may put
right. So it goes before that check is read, in every language that has one.

What is retired is decided by one note and nothing else: `.cache/sozluk/asked/<story>.yaml`, which git does not
hold. Its life:

- It is written when the writer's task of a session asks somebody for work on the entries: the writer, for a
  lack or a failed review, or the people's reviewer, while the review is open. It holds the id of that session
  and a digest of the English of each entry this story made, as it stands at that moment.
- An entry whose English differs from its note was changed by the writer or the reviewer of that session: that
  entry alone is retired, and its note then takes the English as it stands.
- It goes when the writer's task passes and the review has passed: nobody is asked any more.
- A note of another session is never acted on. It is dropped, with a line that names each entry whose English
  differs from it, so a run that was stopped or stuck leaves nothing behind that a later change by hand could
  set off. No stamp is read here at all, so a new version of kitap's stamps retires nothing either.

The digest of a text reads what kitap's stamp reads (kitap's `stampOf` and `blocksOf`): the blocks between
empty lines, each with its runs of white space as one space and its bound words as the words alone. So a text
that is saved again with other line breaks is the same text. An entry whose `entry.yaml` cannot be read, or whose
text is missing, has no digest: it is a fault the writer's check reports, and nothing is retired for it.

Nothing is removed without a copy. Every file of a retire is copied first to `.cache/sozluk/retired/<time>/`,
under the path it has in the book; the copies are read back; the list of what will go is written to `plan.txt`;
and only then is anything removed, each with its line, printed and added to `retired.txt` as it happens. A
launcher says each line once, also those of a run that was killed before it could (`unsaid`).

- A changed text: `text/<lang>.md` of every language goes, with the `text` line of its stamps, and a draft a
  model wrote is withdrawn from its record. The next run of the translation writes the entry as one that is new.
- A changed title, `born`, `died` or `role`: the key goes from the entry's catalogue of every language, with
  its stamp. The text stays. The next run of the translation asks for the key, and its reviewer reads it.
"""

import hashlib
import re
import shutil
import time
from pathlib import Path

import yaml

from .disk import load
from .glossary import LANGUAGE, entries_dir, root, text_of

NOTES = Path(".cache") / "sozluk" / "asked"
STRINGS = ("title", "born", "died", "role")
KEPT = Path(".cache") / "sozluk" / "retired"
LINES, PLAN, SAID = "retired.txt", "plan.txt", "said"
_BOUND = re.compile(r"\[([^\]]+)\]\(#[^)\s]+\)")


def _sha(value):
    return hashlib.sha256(str(value).encode()).hexdigest()[:16]


def plain(md):
    """A text as kitap's stamp reads it: its blocks, each with white space squeezed and bindings taken out."""
    blocks = [" ".join(_BOUND.sub(r"\1", block).split()) for block in re.split(r"\n\s*\n", md)]
    return "\n\n".join(block for block in blocks if block)


def state(home):
    """The English of an entry as a digest of each part: its text, and its title and fixed line. None where
    the entry cannot be read as it stands: its `entry.yaml` is no mapping, or its text is not there."""
    text, meta = text_of(home), load(home / "entry.yaml") if (home / "entry.yaml").is_file() else None
    if not isinstance(meta, dict) or not text.is_file():
        return None
    return {"text": _sha(plain(text.read_text(encoding="utf-8"))),
            **{key: _sha(str(meta[key]).strip()) if meta.get(key) is not None else None for key in STRINGS}}


def file_of(story):
    return root(story) / NOTES / f"{story.name}.yaml"


def _held(story):
    held = load(file_of(story)) if file_of(story).is_file() else None
    return held if isinstance(held, dict) and isinstance(held.get("entries"), dict) else None


def notes(story, session):
    """The note of this session, {id: digests}: nothing where there is none, or where it is another session's."""
    held = _held(story)
    return held["entries"] if held and session and held.get("session") == session else {}


def _write(story, session, entries):
    file = file_of(story)
    if not entries:
        file.unlink(missing_ok=True)
        return
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("# The English of each entry as it stood when the people's writer or reviewer was asked for work,\n"
                    "# and the session that asked (sozluk.retire). Winslow writes and removes this file.\n"
                    + yaml.safe_dump({"session": session, "entries": entries}, sort_keys=True), encoding="utf-8")


def drop_old(story, session):
    """Drops a note that another session wrote, and returns a line for it: such a note is never acted on. The
    line names each entry whose English differs from it, since a translation of one may be out of date."""
    held = _held(story)
    # outside a session nothing is decided: a read by hand drops no note
    if session and file_of(story).is_file() and (held is None or held.get("session") != session):
        homes = entries_dir(story)
        differ = sorted(str(id) for id, was in (held or {}).get("entries", {}).items()
                        if state(homes / str(id)) not in (None, was))
        line = (f"dropped the note of an earlier run, {(held or {}).get('session') or 'unknown'}: nothing is "
                f"retired from it. The English of {', '.join(differ) or 'no entry'} differs from that note"
                + ("; a translation of it may be out of date, and no run says so" if differ else ""))
        # kept with the retires, so a launcher says the line at its end and the old note can be read again
        kept = root(story) / KEPT / (time.strftime("%Y%m%dT%H%M%S", time.gmtime()) + "-note")
        while kept.exists():
            kept = kept.with_name(kept.name + "x")
        kept.mkdir(parents=True)
        shutil.move(str(file_of(story)), str(kept / file_of(story).name))
        (kept / LINES).write_text(f"{line}\n", encoding="utf-8")
        return [line]
    return []


def note(story, session, ids):
    """Somebody is asked for work on the entries: the English of each of these entries is noted as it stands,
    where it can be read and has no note yet in this session. The first note of a session stays: what counts is
    what the entry was before the work."""
    if not session:
        return
    held, homes = notes(story, session), entries_dir(story)
    new = {id: found for id in ids if id not in held for found in [state(homes / id)] if found}
    if new:
        _write(story, session, {**held, **new})


def clear(story):
    """Nobody is asked for work on the entries: no entry is being written again."""
    file_of(story).unlink(missing_ok=True)


def languages(home):
    """Each language an entry has anything of, but the one it is written in."""
    found = {file.stem for folder, pattern in ((home / "text", "*.md"), (home / "i18n", "*.yaml"),
                                               (home / "i18n" / "stamps", "*.yaml"),
                                               (home / "i18n" / "machine", "*.yaml"))
             for file in folder.glob(pattern)}
    return sorted(found - {LANGUAGE})


def _section(file, name):
    """The lines of one top-level key of a YAML file as (number, key, line), for the keys right under it."""
    found, inside = [], False
    if not file.is_file():
        return found
    for at, line in enumerate(file.read_text(encoding="utf-8").splitlines(keepends=True)):
        if re.match(r"\S", line):
            inside = line.split("#")[0].strip() == f"{name}:"
            continue
        mark = re.match(r"[ \t]+(?:\"([^\"]+)\"|'([^']+)'|([^\s:#][^:]*)):", line)
        if inside and mark:
            found.append((at, next(key for key in mark.groups() if key), line))
    return found


def _stamped(home, lang, section, key):
    return any(found == key for _, found, _ in _section(home / "i18n" / "stamps" / f"{lang}.yaml", section))


def _catalogued(home, lang, key):
    values = load(home / "i18n" / f"{lang}.yaml") if (home / "i18n" / f"{lang}.yaml").is_file() else None
    if not isinstance(values, dict):
        return False
    nested = values.get("entry")
    return f"entry.{key}" in values or (isinstance(nested, dict) and key in nested)


def _drafted(home, lang):
    from lisan import record
    try:
        return "text" in record.drafts(home, lang)
    except ValueError:
        return False


def outdated(story, session, ids):
    """(entry folder, language, part) of each translation of an entry of this story whose English differs from
    this session's note: `text`, or a key of the catalogue such as `entry.role`. `ids` are the entries this
    story made, and no other is read. It reads the note and the files, and no stamp. An entry that cannot be
    read now is skipped, and so is a part its note does not hold: neither is a reason to remove anything."""
    found, homes = [], entries_dir(story)
    for id, was in notes(story, session).items():
        home = homes / str(id)
        now = state(home)
        if str(id) not in ids or not isinstance(was, dict) or now is None or now == was:
            continue
        for lang in languages(home):
            if "text" in was and now["text"] != was["text"] and (
                    (home / "text" / f"{lang}.md").is_file() or _stamped(home, lang, "pages", "text")
                    or _drafted(home, lang)):
                found.append((home, lang, "text"))
            found += [(home, lang, f"entry.{key}") for key in STRINGS if key in was and now[key] != was[key]
                      and (_catalogued(home, lang, key) or _stamped(home, lang, "strings", f"entry.{key}"))]
    return found


def _keep(book, kept, file):
    """A copy of a file under the folder of this retire, at the path it has in the book, read back. Once: a
    file that two parts change is copied as it was before the first."""
    target = kept / file.relative_to(book)
    if file.is_file() and not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, target)
    if file.is_file() and target.read_bytes() != file.read_bytes():
        raise OSError(f"the copy of {file} under {kept} is not the file: nothing is removed")


def _drop(file, section, key):
    """Takes one key out of one section of a stamps file, and leaves every other line as kitap wrote it."""
    gone = {at for at, found, _ in _section(file, section) if found == key}
    if gone:
        lines = file.read_text(encoding="utf-8").splitlines(keepends=True)
        file.write_text("".join(line for at, line in enumerate(lines) if at not in gone), encoding="utf-8")


def _uncatalogue(file, key):
    """Takes a key out of an entry's catalogue, flat or nested. Where the key stands on one line of its own,
    that line goes and every other line stays as it is. Where it does not, as with a value over several lines,
    the file is written again from what it holds: it is never left as a file that cannot be read."""
    values = load(file)
    if not isinstance(values, dict):
        return
    wanted = {name: value for name, value in values.items() if name != f"entry.{key}"}
    if isinstance(wanted.get("entry"), dict):
        wanted["entry"] = {name: value for name, value in wanted["entry"].items() if name != key}
    lines = file.read_text(encoding="utf-8").splitlines(keepends=True)
    text = "".join(line for line in lines if not re.match(rf"[\"']?entry\.{re.escape(key)}[\"']?[ \t]*:", line))
    try:
        same = (yaml.safe_load(text) or {}) == wanted
    except yaml.YAMLError:
        same = False
    file.write_text(text if same else yaml.safe_dump(wanted, allow_unicode=True, sort_keys=False), encoding="utf-8")


def retire(story, session, ids, say=None, now=None):
    """Takes away each outdated translation and returns the lines, one for each file and language. Every copy
    is made and read back, and the plan is written, before the first file goes. `say` is called with each line
    as its file goes, so a run that is stopped halfway has said what it did. The note then takes the English
    as it stands, so nothing is retired twice."""
    from lisan import record
    book, found = root(story).resolve(), outdated(story, session, ids)
    if not found:
        return []
    kept = book / KEPT / time.strftime("%Y%m%dT%H%M%S", time.gmtime(now))
    while kept.exists():
        kept = kept.with_name(kept.name + "x")
    work = []
    for home, lang, part in found:
        home = home.resolve()
        files = {"text": home / "text" / f"{lang}.md", "stamps": home / "i18n" / "stamps" / f"{lang}.yaml",
                 "catalogue": home / "i18n" / f"{lang}.yaml"}
        what = files["text"] if part == "text" else files["catalogue"]
        line = (f"retired in {lang}: {what.relative_to(book)}{'' if part == 'text' else f', the key {part}'}: "
                f"the English of `{home.name}` changed while its writer or its reviewer was at work. A run of "
                f"the translation into {lang} is owed, and until then the site shows it in English. The copy "
                f"is under {kept.relative_to(book)}/")
        work.append((home, lang, part, files, line))
    for _, _, _, files, _ in work:
        for file in files.values():
            _keep(book, kept, file)
    kept.mkdir(parents=True, exist_ok=True)
    (kept / PLAN).write_text("".join(f"{line}\n" for *_, line in work), encoding="utf-8")
    said = []
    for home, lang, part, files, line in work:
        if part == "text":
            files["text"].unlink(missing_ok=True)
            _drop(files["stamps"], "pages", "text")
            if _drafted(home, lang):
                record.add(home, lang, {"text": "text", "withdrawn": "its English was written again"})
        else:
            if files["catalogue"].is_file():
                _uncatalogue(files["catalogue"], part.removeprefix("entry."))
            _drop(files["stamps"], "strings", part)
        with (kept / LINES).open("a", encoding="utf-8") as lines:
            lines.write(f"{line}\n")
        said.append(line)
        if say:
            say(line)
    held = notes(story, session)
    _write(story, session, {**held, **{home.name: state(home) for home, *_ in work}})
    return said


def unsaid(book, mark=True):
    """The lines of each retire the book kept that no launcher has said yet, oldest first, and with `mark` they
    count as said from now on. So a launcher that was killed after a retire leaves its lines to the next one."""
    out = []
    for file in sorted((Path(book) / KEPT).glob(f"*/{LINES}")):
        if (file.parent / SAID).exists():
            continue
        out += [line for line in file.read_text(encoding="utf-8").splitlines() if line.strip()]
        if mark:
            (file.parent / SAID).write_text("a launcher said these lines\n", encoding="utf-8")
    return out

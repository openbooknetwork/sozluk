"""What the glossary reads from the disk and how it says what is missing."""

import hashlib
import json
import re
import subprocess

import yaml
from winslow import fingerprint

from .cleantext import clean_paths

_BOOL = "tag:yaml.org,2002:bool"
_TIMESTAMP = "tag:yaml.org,2002:timestamp"


class _Loader(yaml.SafeLoader):
    """YAML with JSON's scalars: `no` and `1066-10-14` are the words an agent wrote, not a boolean and a date."""


_Loader.yaml_implicit_resolvers = {
    first: [(tag, pattern) for tag, pattern in rules if tag not in (_BOOL, _TIMESTAMP)]
    for first, rules in yaml.SafeLoader.yaml_implicit_resolvers.items()}
_Loader.add_implicit_resolver(_BOOL, re.compile(r"^(?:true|false)$"), list("tf"))


def read_yaml(file):
    """A YAML file's data and what stops it from parsing: (data, None) or (None, the reason, with its line)."""
    try:
        return yaml.load(file.read_text(errors="replace"), Loader=_Loader), None
    except yaml.YAMLError as error:
        where = getattr(error, "problem_mark", None)
        return None, f"line {where.line + 1}: {error.problem}" if where else " ".join(str(error).split())


def load(file):
    """A file as it parses, or None where it is missing or does not."""
    data, problem = read_yaml(file) if file.is_file() else (None, None)
    return None if problem else data


def written(file):
    """True when the file exists and holds more than white space."""
    return file.is_file() and bool(file.read_text().strip())


def tally(lacks, *rules, unit="times"):
    """What is lacking in a line: each kind of gap once, with how many have it. Each rule is a pattern and what
    takes its place, applied in order, so that two lacks of one kind read alike."""
    kinds = {}
    for lack in lacks:
        for pattern, to in rules:
            lack = re.sub(pattern, to, lack)
        kinds[lack] = kinds.get(lack, 0) + 1
    return "; ".join(kind if count == 1 else f"{kind} ({count} {unit})" for kind, count in kinds.items())


def first(lacks, count=40):
    """The first lacks of a list, and how many more there are."""
    more = len(lacks) - count
    return lacks[:count] + ([f"and {more} more"] if more > 0 else [])


def run(command, cwd, timeout=900):
    """What a command prints, and whether it ended well. A command that cannot run says so."""
    try:
        done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return [f"{command[0]} did not end within {timeout // 60} minutes"], False
    except FileNotFoundError:
        return [f"{command[0]} cannot be found"], False
    return (done.stdout + done.stderr).strip().splitlines(), done.returncode == 0


def digest(parts=(), paths=()):
    """A fingerprint of a producer's work: the canonical JSON of the parts it owns in files it shares, then the
    content of the files and folders that are its own. A glossary link is no part of any work (sozluk.cleantext).
    A book that keeps a snapshot of each version gives its own in the place of this one."""
    text = json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str)
    with clean_paths(paths) as read:
        files = fingerprint(*read) if paths else ""
    return hashlib.sha256(f"{text}\n{files}".encode()).hexdigest()

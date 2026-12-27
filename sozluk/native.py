"""A person's name as the person's own world wrote it: "源 頼朝" for Minamoto no Yoritomo.

It is stored once, in the entry's `entry.yaml`, as `native: {text: "源 頼朝", lang: ja}` or `native: none`. kitap
shows it in parentheses beside the title, in every language but the one of `lang`. It is never written into an
entry's text or a translation, and it is no string of a catalogue: nothing of it is translated.

The namer finds it in a source, and the names file holds it with its quote:

    native:
      text: "源 頼朝"
      lang: ja
      file: content/<story>/.names-people/<a file>.txt
      quote: "Minamoto no Yoritomo (源 頼朝, 1147-1199) was"

or, where no source gives such a form, or the form is the title itself:

    native: none
    native_why: "the title is the name as he wrote it"

Which form is the person's own is the namer's judgment and the reviewer's. What is counted here is the shape of
the field and the script of its letters, by a fixed table. Nothing here guesses.
"""

import re
import unicodedata

NONE = "none"
# a language tag: a primary part of two or three letters, and parts after it
TAG = re.compile(r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})*\Z")
# the marks that set a name apart: kitap writes the parentheses itself
BRACKETS = "()[]{}（）［］【】〔〕「」『』"

# The scripts a language writes its names in, by the first part of its tag. A script is the word that begins the
# Unicode name of each of its letters. No code guesses the script of a language that is not here: the tag then
# names the script itself, `chg-Arab`, which the namer can write. So no namer is asked to change this table.
LATIN = ("LATIN",)
HAN = ("CJK", "IDEOGRAPHIC")
SCRIPTS = {
    "ja": (*HAN, "HIRAGANA", "KATAKANA", "KATAKANA-HIRAGANA"), "zh": HAN, "lzh": HAN, "yue": HAN,
    "ko": ("HANGUL", *HAN),
    "ar": ("ARABIC",), "fa": ("ARABIC",), "ota": ("ARABIC",), "ur": ("ARABIC",), "ps": ("ARABIC",),
    "el": ("GREEK",), "grc": ("GREEK",),
    "ru": ("CYRILLIC",), "uk": ("CYRILLIC",), "be": ("CYRILLIC",), "bg": ("CYRILLIC",), "mk": ("CYRILLIC",),
    "sr": ("CYRILLIC", "LATIN"), "kk": ("CYRILLIC",), "cu": ("CYRILLIC",), "mn": ("CYRILLIC", "MONGOLIAN"),
    "he": ("HEBREW",), "yi": ("HEBREW",), "syr": ("SYRIAC",),
    "hi": ("DEVANAGARI",), "sa": ("DEVANAGARI",), "mr": ("DEVANAGARI",), "ne": ("DEVANAGARI",),
    "bn": ("BENGALI",), "ta": ("TAMIL",), "th": ("THAI",), "bo": ("TIBETAN",),
    "hy": ("ARMENIAN",), "xcl": ("ARMENIAN",), "ka": ("GEORGIAN",), "am": ("ETHIOPIC",), "gez": ("ETHIOPIC",),
    "cop": ("COPTIC", "GREEK"), "akk": ("CUNEIFORM",), "egy": ("EGYPTIAN",),
    **dict.fromkeys(("la", "en", "fr", "de", "es", "it", "pt", "nl", "tr", "pl", "cs", "sk", "hu", "ro", "sv", "da",
                     "no", "fi", "is", "ga", "cy", "ca", "hr", "sl", "sq", "lt", "lv", "et", "az", "vi", "id"),
                    LATIN),
}


# A script the tag names itself, as its second part: it comes before the table, so `zh-Latn` is Latin letters.
NAMED = {"Arab": ("ARABIC",), "Latn": LATIN, "Cyrl": ("CYRILLIC",), "Grek": ("GREEK",), "Hebr": ("HEBREW",),
         "Hani": HAN, "Hans": HAN, "Hant": HAN, "Jpan": (*HAN, "HIRAGANA", "KATAKANA", "KATAKANA-HIRAGANA"),
         "Kore": ("HANGUL", *HAN), "Deva": ("DEVANAGARI",), "Beng": ("BENGALI",), "Taml": ("TAMIL",),
         "Thai": ("THAI",), "Tibt": ("TIBETAN",), "Armn": ("ARMENIAN",), "Geor": ("GEORGIAN",),
         "Ethi": ("ETHIOPIC",), "Syrc": ("SYRIAC",), "Mong": ("MONGOLIAN",), "Copt": ("COPTIC", "GREEK"),
         "Xsux": ("CUNEIFORM",), "Egyp": ("EGYPTIAN",), "Runr": ("RUNIC",)}
# what may stand between the letters of a name: the dot between two names in kana, an apostrophe, a hyphen
JOINERS = "・·'’ʻ-‐"


def scripts_of(lang):
    """The scripts of a tag: those its second part names, else those of its language in the table, else None."""
    parts = lang.split("-")
    if len(parts) > 1 and len(parts[1]) == 4 and parts[1].isalpha():
        return NAMED.get(parts[1].title())
    return SCRIPTS.get(parts[0])


def letters(text):
    """The letters of a text: what a script is asked of. Spaces, digits, marks and accents that stand alone are
    not letters."""
    return [ch for ch in text if unicodedata.category(ch).startswith("L")]


def script(ch):
    """The first word of a letter's Unicode name, which names its script: CJK, HIRAGANA, ARABIC, LATIN."""
    return unicodedata.name(ch, "UNKNOWN").split(" ")[0]


def shape_lacks(value, default, title=None, also=()):
    """What the field lacks, a line each, wherever it stands: `none`, or a mapping with `text` and `lang`. The
    names beside it are the person's title and other names: the form is none of them. `default` is the language
    the entry is written in."""
    if value == NONE:
        return []
    if not isinstance(value, dict) or not all(isinstance(value.get(key), str) and value[key]
                                              for key in ("text", "lang")):
        return ["`native` as a mapping with `text` and `lang`, each in quotes, or as the word none"]
    text, lang, lacks = value["text"], value["lang"], []
    if "\n" in text or text != text.strip():
        lacks.append("`native.text` as one line with no space before or after it")
    if any(mark in text for mark in BRACKETS):
        lacks.append("`native.text` with no parentheses or brackets: the book writes them itself")
    if text == title or text in also:
        lacks.append(f"`native.text` that is not the title or another name of the person, as `{text}` is: where "
                     "the person's own form is the title, write `native: none`")
    elif title and text in title:
        lacks.append(f"a title that does not hold `{text}`: the book shows it beside the title")
    if not TAG.match(lang):
        lacks.append(f"`native.lang` as a language tag, such as ja, ota or grc, not `{lang}`")
        return lacks
    if lang.split("-")[0] == default.split("-")[0]:
        lacks.append(f"`native.lang` that is not {default}, the language the entry is written in: a name in the "
                     "entry's own language is its title, and `native` is none")
    scripts = scripts_of(lang)
    if scripts is None:
        lacks.append(f"`native.lang` with its script: the table of scripts does not hold `{lang}`, so write the "
                     f"script as the second part of the tag, `{lang.split('-')[0]}-Arab`. The scripts: "
                     f"{', '.join(NAMED)}")
        return lacks
    # A name is letters, the marks that sit on them, spaces and a few joiners. A year, a comma or a slash
    # beside it is no part of the name, also where the source's sentence has them.
    rest = [ch for ch in text if ch not in JOINERS and unicodedata.category(ch)[0] not in "LM"
            and unicodedata.category(ch) != "Zs"]
    if rest:
        lacks.append(f"`native.text` as the name alone: letters, spaces and {' '.join(JOINERS)}, and not `{rest[0]}`")
    found = [ch for ch in letters(text) if ch not in JOINERS]
    if not found:
        lacks.append("`native.text` with a letter in it")
    other = [ch for ch in found if script(ch) not in scripts]
    if other:
        lacks.append(f"`native.text` in the script of `{lang}` ({', '.join(scripts)}): {len(other)} of its "
                     f"letters are not, the first is `{other[0]}` ({script(other[0])})")
    return lacks


def held(value):
    """What an entry holds of the names file's field: the text and the language, or none."""
    if isinstance(value, dict):
        return {"text": value.get("text"), "lang": value.get("lang")}
    return value


def repeats(md, value):
    """How many times a text writes the form in parentheses: kitap shows it beside the title, so in a text it
    would stand twice. The exact letters are counted, in the two kinds of parentheses, and nothing like them."""
    if not isinstance(value, dict) or not isinstance(value.get("text"), str) or not value["text"]:
        return 0
    return sum(md.count(f"{open_}{value['text']}{close}") for open_, close in (("(", ")"), ("（", "）")))

"""Spotting swear words and slurs in names and titles people choose.

Words are compared whole, after ignoring case and accents, so innocent words that contain one
("Scunthorpe", "assessment", "class", "title", "Dickens") pass. A word may be spelled with common
stand-ins (`sh1t`, `a$$`, `f*ck`) and with letters repeated (`fuuuck`). Spacing a word out
(`f u c k`) and look-alike letters from other alphabets are not caught.
"""

import re
import unicodedata

# Matched anywhere inside a word ("clusterfuck", "motherfucker").
ANYWHERE = ("fuck",)

# Matched at the start of a word, whatever follows ("shitty", "bitches", "cunts").
STARTS = (
    "shit",
    "bullshit",
    "horseshit",
    "dipshit",
    "batshit",
    "cunt",
    "bitch",
    "bastard",
    "asshol",
    "arsehol",
    "dumbass",
    "jackass",
    "smartass",
    "cocksuck",
    "dickhead",
    "bollock",
    "slut",
    "whore",
    "faggot",
    "piss",
)

# Matched only as the whole word: each is the start of some innocent one ("cocktail",
# "cumulative", "title", "niggle", "Wankel", "retardant"). "Dick" is a first name, so only
# "dickhead" is listed.
WHOLE = (
    "ass",
    "asses",
    "arse",
    "arses",
    "cock",
    "cocks",
    "prick",
    "pricks",
    "cum",
    "tit",
    "tits",
    "titties",
    "twat",
    "twats",
    "wank",
    "wanks",
    "wanker",
    "wankers",
    "wanking",
    "fag",
    "fags",
    "nigger",
    "niggers",
    "nigga",
    "niggas",
    "retard",
    "retards",
    "retarded",
)

# What else may stand for a letter. `*` stands for any letter but the first.
STAND_INS = {"a": "@4", "e": "3", "i": "1!", "l": "1", "o": "0", "s": "5$", "t": "7"}

# Anything else separates words: spaces, hyphens, underscores, dots, other punctuation.
WORD = re.compile(r"[a-z0-9*@$!]+")


def letter(char: str, *, first: bool) -> str:
    """A pattern for one letter of a listed word: the letter or a stand-in, one or more times."""
    wildcard = "" if first else "*"
    return f"[{re.escape(char + STAND_INS.get(char, '') + wildcard)}]+"


def spelled(word: str) -> str:
    """A pattern for a listed word however it is spelled (`f*ck`, `fuuuck`, `sh1t`)."""
    return "".join(letter(c, first=i == 0) for i, c in enumerate(word))


def alternatives(words: tuple[str, ...]) -> str:
    return "|".join(spelled(w) for w in words)


IS_OFFENSIVE = re.compile(
    rf"(?:{alternatives(WHOLE)})"
    rf"|(?:{alternatives(STARTS)})[a-z0-9*@$!]*"
    rf"|[a-z0-9*@$!]*(?:{alternatives(ANYWHERE)})[a-z0-9*@$!]*"
)


def plain(text: str) -> str:
    """The text in lower case with accents removed (`Fück` reads as `fuck`)."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def readings(word: str) -> set[str]:
    """The ways to read a word: as typed, and without its trailing number (`ASS2`).

    `!` and `*` at either end are punctuation or emphasis (`shit!`, `*fuck*`), not letters.
    """
    word = word.strip("!*")
    return {word, word.rstrip("0123456789")}


def is_offensive_word(word: str) -> bool:
    return any(IS_OFFENSIVE.fullmatch(reading) for reading in readings(word))


def contains_offensive_language(text: str) -> bool:
    """True when any word of the text is a swear word or slur."""
    return any(is_offensive_word(word) for word in WORD.findall(plain(text)))

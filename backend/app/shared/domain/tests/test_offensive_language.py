import pytest

from app.shared.domain.offensive_language import contains_offensive_language


@pytest.mark.parametrize(
    "text",
    [
        "fuck",
        "Fuck this",
        "FUCK",
        "What the fuck",
        "fucking release",
        "clusterfuck",
        "Motherfucker",
        "f*ck",
        "f**k",
        "fuuuuck",
        "Fück",
        "shit",
        "sh1t list",
        "Shitty sprint",
        "bullshit",
        "shit!",
        "*fuck*",
        "fuck-team",
        "fuck_team",
        "ass",
        "a$$",
        "ASS2",
        "asshole",
        "dumbass ideas",
        "cunt",
        "bitches",
        "wanker",
        "dickhead",
    ],
)
def test_swear_words_are_offensive(text: str) -> None:
    assert contains_offensive_language(text)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "Website relaunch",
        "Scunthorpe",
        "Assessment",
        "class",
        "Passwords",
        "Title page",
        "Dick Smith",
        "Dickens",
        "Cocktail menu",
        "Cumulative totals",
        "Arsenal",
        "Niggle",
        "Wankel engine",
        "Fire retardant",
        "Bitcoin",
        "Hancock",
        "Analysis",
        "API",
        "OPS",
        "Mobile app 2.0",
        "Zoë Ångström",
    ],
)
def test_ordinary_words_are_not(text: str) -> None:
    assert not contains_offensive_language(text)

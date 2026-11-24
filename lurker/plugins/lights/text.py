import re
from collections.abc import Collection
from dataclasses import dataclass
from difflib import SequenceMatcher

_TOKEN_HIT = 0.8  # similarity from which a name token counts as mentioned
_MIN_COMPOUND = 4  # shortest token allowed to match as a German compound prefix
_IRRELEVANT_WORDS = {
    "light", "lights", "lamp", "lamps", "licht", "lichter", "lampe", "lampen", "room", "zimmer",
    "on", "in", "the", "a", "an", "of", "at", "to", "for", "with", "by",
    "ein", "eine", "einem", "einen", "der", "die", "das", "den", "dem", "des",
    "auf", "mit", "von", "zu", "bei", "nach", "über", "unter",
}


@dataclass(frozen=True, slots=True)
class _Match:
    """Lexical evidence for one candidate name against the query."""

    name: str
    """The candidate light name."""
    position: int
    """Index of the name in the input collection. Only used as a stable tie-breaker, so equally similar names always keep their configured order."""
    hits: int
    """How many of the name's tokens occur in the query"""
    similarity: float
    """Mean similarity over all name tokens, i.e. how much of the whole name is
       backed by the query. Orders the names inside a hit group, so a fully mentioned name
       ("Wohnzimmerlampe" -> "Wohnzimmer Lampe") outranks names that only share a token."""


def select_names_by_query(query: str, names: Collection[str]) -> list[str]:
    """
    Return the names sharing the strongest lexical evidence in the query, most similar first.
    Names are grouped by how many of their tokens matched, then ordered by mean similarity.
    """
    words = _words(query)
    if not words:
        return []
    matches = [_match(name, position, words) for position, name in enumerate(names)]
    best_hit_count = max((match.hits for match in matches), default=0)
    if best_hit_count == 0:
        return []
    best = sorted(
        (match for match in matches if match.hits == best_hit_count),
        key=lambda match: (-match.similarity, match.position),
    )
    return [match.name for match in best]


def _words(query: str) -> list[str]:
    return re.findall(r"\w+", query.lower())


def _tokens(name: str) -> list[str]:
    """Split a light name into significant lowercase tokens, dropping filler words."""
    return [
        word
        for word in re.split(r"\W+", name.lower())
        if word and (len(word) >= 2 or word.isdigit()) and word not in _IRRELEVANT_WORDS
    ]


def _similarity(name_token: str, word: str) -> float:
    if name_token == word:
        return 1.0
    # German compounds keep the modifier in front: "couch" is a prefix of "couchlampe".
    if len(name_token) >= _MIN_COMPOUND and word.startswith(name_token):
        return 1.0
    return SequenceMatcher(None, name_token, word).ratio()


def _match(name: str, position: int, words: list[str]) -> _Match:
    tokens = _tokens(name)
    if not tokens:
        return _Match(name=name, position=position, hits=0, similarity=0.0)
    similarities = [max(_similarity(token, word) for word in words) for token in tokens]
    hits = sum(1 for similarity in similarities if similarity >= _TOKEN_HIT)
    return _Match(name=name, position=position, hits=hits, similarity=sum(similarities) / len(similarities))

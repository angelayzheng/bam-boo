"""Framework-free challenge-name matching and relevance rules."""

import re
from difflib import SequenceMatcher


def name_match_score(name: str, query: str) -> tuple[int, float] | None:
    """Rank exact names, substrings, keywords, then fuzzy full-name matches."""
    name = " ".join(name.casefold().split())
    query = " ".join(query.casefold().split())
    similarity = SequenceMatcher(None, query, name).ratio()
    if query == name:
        return 3, similarity
    if query in name:
        return 2, similarity

    keywords = re.findall(r"\w+", query)
    words = re.findall(r"\w+", name)
    if keywords and words:
        scores = [
            max(_keyword_match_score(keyword, word) for word in words)
            for keyword in keywords
        ]
        if all(score >= 0.75 for score in scores):
            return 1, sum(scores) / len(scores)

    if len(keywords) == 1 and similarity >= 0.6:
        return 0, similarity
    return None


def _keyword_match_score(keyword: str, word: str) -> float:
    if keyword in word:
        return 1.0
    if len(keyword) < 4:
        return 0.0
    return SequenceMatcher(None, keyword, word).ratio()

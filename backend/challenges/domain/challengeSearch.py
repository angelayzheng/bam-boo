"""Framework-free challenge-name matching and relevance rules."""

import re
from difflib import SequenceMatcher

MIN_TYPO_LENGTH = 5
KEYWORD_SIMILARITY_THRESHOLD = 0.8


def name_match_score(name: str, query: str) -> tuple[int, float] | None:
    """Rank exact names, substrings, keywords, then fuzzy full-name matches."""
    name = " ".join(name.casefold().split())
    query = " ".join(query.casefold().split())
    if query == name:
        return 3, 1.0

    keywords = re.findall(r"\w+", query)
    if len(keywords) > 1:
        keywords = [keyword for keyword in keywords if len(keyword) >= 3]
        if not keywords:
            return None
        query = " ".join(keywords)

    similarity = SequenceMatcher(None, query, name).ratio()
    if query in name:
        return 2, similarity

    words = re.findall(r"\w+", name)
    if keywords and words:
        scores = [
            max(_keyword_match_score(keyword, word) for word in words)
            for keyword in keywords
        ]
        if all(score >= KEYWORD_SIMILARITY_THRESHOLD for score in scores):
            return 1, sum(scores) / len(scores)

    if len(keywords) == 1 and len(keywords[0]) >= MIN_TYPO_LENGTH and similarity >= 0.6:
        return 0, similarity
    return None


def _keyword_match_score(keyword: str, word: str) -> float:
    if keyword in word:
        return 1.0
    if len(keyword) < MIN_TYPO_LENGTH:
        return 0.0
    return SequenceMatcher(None, keyword, word).ratio()

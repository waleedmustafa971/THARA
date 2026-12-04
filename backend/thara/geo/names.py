"""Name normalisation and matching for geographic reconciliation."""
from __future__ import annotations

import difflib
import re
import unicodedata

_PREFIXES = re.compile(r"\b(al|el|ad|ar|as|ash|at|az|an|aj|ed|er|es|en|um|om)\b[\s\-]*")
_STOP = re.compile(r"\b(locality|state|rural|town|city|pca|area|mahaliya|wilayat)\b")


def normalize(name: str | None) -> str:
    """Aggressive, deterministic normalisation of Sudanese place names.

    Lower-cases, strips accents and punctuation, removes Arabic definite-article
    transliterations (al/el/ad/...) and generic words, and folds common
    transliteration variants (ou→u, ee→i, double letters).
    """
    if name is None:
        return ""
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    s = s.lower().replace("'", "").replace("`", "")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = _PREFIXES.sub("", s)
    s = _STOP.sub(" ", s)
    s = s.replace("ou", "u").replace("ee", "i").replace("oo", "u").replace("kh", "k").replace("q", "g")
    s = re.sub(r"(.)\1+", r"\1", s)   # collapse double letters
    s = re.sub(r"\s+", "", s)
    return s


def best_match(query: str, candidates: dict[str, str], cutoff: float = 0.86) -> tuple[str | None, float]:
    """Return (geo_id, score) of the best fuzzy match among normalised candidate names."""
    q = normalize(query)
    if not q:
        return None, 0.0
    if q in candidates:
        return candidates[q], 1.0
    hits = difflib.get_close_matches(q, list(candidates), n=1, cutoff=cutoff)
    if not hits:
        return None, 0.0
    score = difflib.SequenceMatcher(None, q, hits[0]).ratio()
    return candidates[hits[0]], score

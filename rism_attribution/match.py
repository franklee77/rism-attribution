"""Fast IDF-weighted n-gram inverted index + calibrated local alignment matcher over RISM (Matcher v3).

Builds a compact (~220 MB) memory-mappable NumPy CSR inverted index over all ~2.15M
RISM incipits (chromatic 4-grams + grace-inclusive chromatic 4-grams + diatonic 5-grams)
in data/rism/inv_index/, enabling <100 ms blind search per Breitkopf query with:
  - Transposition invariance (chromatic semitone intervals)
  - Accidental/key-signature fault tolerance (diatonic step intervals)
  - Rest-aware inter-onset interval (IOI) rhythm matching & grace-inclusive alignment
  - Corpus-calibrated absolute IDF specificity & interval-entropy gating
  - Query-relative coverage enforced at ALL lengths (no short-target or mlen>=7 loopholes)
  - Hard vetoes on contradictory vocal lyrics, cross-genre vocal<->instrumental collisions,
    and chronological impossibilities (via composer birth/death & source dates)
  - RISM 773 parent collection inheritance + 100$j / 700$4=cmp|att attribution separation
  - Person-level composer authority with German umlaut expansion, noble particle stripping,
    expanded 18th-c orthography equivalences, and homonymous-family given-name disambiguation
  - Un-incipited RISM survival check (detecting surviving RISM A/I prints & un-incipited MSS)
  - Bounded Opus/Raccolta set-cluster boost evaluated strictly on unboosted base_score
  - Clean 7-bucket classification (incl. AMBIGUOUS_FORMULA & ANONYMUS_CONCORDANCE_CANDIDATE)
    with decoy-FDR-calibrated confidence tiers (TIER_A_HIGH / TIER_B_REVIEW / TIER_C_LOW)
"""
from __future__ import annotations

import json
import math
import re
import sqlite3
import time
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

from .pae import infer_key_from_sig, parse_pae
from .verify_omr import extract_text_incipit_from_record

_PKG_PARENT = Path(__file__).resolve().parent.parent
ROOT = _PKG_PARENT.parent if _PKG_PARENT.name == "src" else _PKG_PARENT
RISM_DIR = ROOT / "data" / "rism"

# Chromatic 4-gram: 4 intervals clamped to [-15, 16] (5 bits each -> 2^20 = 1,048,576 buckets)
CHROM_BUCKETS = 1 << 20
# Diatonic 5-gram: 5 intervals clamped to [-7, 8] (4 bits each -> 2^20 = 1,048,576 buckets)
DIAT_BUCKETS = 1 << 20

# Strong-candidate quality floor thresholds (Matcher v3 — decoy-FDR calibrated)
STRONG_ALIGN_MIN = 0.82
STRONG_RHYTHM_MIN = 0.60
STRONG_ALIGN_HIGH = 0.92
STRONG_RHYTHM_HIGH_ALIGN = 0.50
STRONG_SCORE_MIN = 0.85
STRONG_MIN_COVERAGE = 0.65
STRONG_MAX_OFFSET_INSTRUMENTAL = 1

# Confidence tiers (calibrated against reversed + chimeric decoys)
TIER_A_HIGH = "TIER_A_HIGH"
TIER_B_REVIEW = "TIER_B_REVIEW"
TIER_C_LOW = "TIER_C_LOW"

# Un-incipited RISM survival statuses
SURVIVAL_UNINCIPITED_PRINT = "POSSIBLE_UNINCIPITED_PRINT"
SURVIVAL_UNINCIPITED_MS = "POSSIBLE_UNINCIPITED_MS"
SURVIVAL_NO_NAMED_RISM = "NO_NAMED_RISM_SOURCE"

# 7-bucket classification labels (v3)
BUCKET_KNOWN_CONCORDANCE = "KNOWN_CONCORDANCE"
BUCKET_ANONYMUS_CONCORDANCE_CANDIDATE = "ANONYMUS_CONCORDANCE_CANDIDATE"
BUCKET_ATTRIBUTION_CONFLICT = "ATTRIBUTION_CONFLICT"
BUCKET_ALREADY_NOTED_IN_RISM = "ALREADY_NOTED_IN_RISM"
BUCKET_BREITKOPF_ANONYMO_IDENTIFIED = "BREITKOPF_ANONYMO_IDENTIFIED"
BUCKET_AMBIGUOUS_FORMULA = "AMBIGUOUS_FORMULA"
BUCKET_UNMATCHED = "UNMATCHED"

DISCOVERY_BUCKETS = (
    BUCKET_ANONYMUS_CONCORDANCE_CANDIDATE,
    BUCKET_ATTRIBUTION_CONFLICT,
    BUCKET_BREITKOPF_ANONYMO_IDENTIFIED,
)

ALL_BUCKETS = (
    BUCKET_KNOWN_CONCORDANCE,
    BUCKET_ANONYMUS_CONCORDANCE_CANDIDATE,
    BUCKET_ATTRIBUTION_CONFLICT,
    BUCKET_ALREADY_NOTED_IN_RISM,
    BUCKET_BREITKOPF_ANONYMO_IDENTIFIED,
    BUCKET_AMBIGUOUS_FORMULA,
    BUCKET_UNMATCHED,
)

_BREITKOPF_ANON_NAMES = {
    "",
    "anonymo",
    "anonymus",
    "anonymous",
    "anon",
    "anon.",
    "breitkopf anonymo",
    "breitkopf anonymus",
    "incerti",
    "incerto",
    "di diversi",
    "unknown",
}

# Expanded 18th-century surname orthography equivalences (ASCII-folded lowercase)
_SURNAME_EQUIV_GROUPS: Tuple[Tuple[str, ...], ...] = (
    ("hayden", "haydn"),
    ("haendel", "handel"),
    ("ruttini", "rutini"),
    ("stamiz", "stamitz", "stamic"),
    ("galupi", "galuppi"),
    ("filtz", "fils", "filz"),
    ("hasse", "haasse"),
    ("perenni", "perroni"),
    ("gluk", "gluck"),
    ("croener", "croner"),
    ("schwanenberger", "schwanberger"),
    ("aspelmeyer", "aspelmayr", "asplmayr"),
    ("annonville", "hannonville", "dhannonville"),
    ("steffan", "stepan"),
    ("schmittbaur", "schmittbauer"),
    ("sellitti", "sellitto"),
    ("benevento", "robbio", "benvenuto"),
    ("lange", "lang"),
    ("fritsch", "fritzsche", "fritzsch"),
    ("rusch", "rush"),
    ("kohaut", "kohout"),
    ("lienike", "linike"),
    ("sollnitz", "solnitz"),
    ("blochwitz", "blockwitz"),
    ("boehme", "bohme", "bome"),
    ("foerster", "forster"),
    ("hoeckh", "hockh"),
    ("ditters", "dittersdorf"),
    ("wanhal", "vanhal", "vanhall"),
    ("sammartini", "sanmartini"),
    ("boccherini", "bocherini"),
    ("cannabich", "kanabich"),
    ("holzbauer", "holzbaur"),
    ("wagenseil", "wagenseyl"),
    ("pichl", "pichel"),
    ("toeschi", "toesca"),
    ("myslivecek", "misliwecek", "mislivecek"),
    ("schaffrath", "schafrath"),
    ("graupner", "graubner"),
    ("telemann", "teleman"),
    ("hoffmann", "hofmann", "hoffman"),
    ("muller", "mueller", "miller"),
    ("schmidt", "schmid", "schmitt"),
    ("reichardt", "reichard"),
    ("naumann", "nauman"),
    ("kreusser", "kreuser"),
    ("schwindl", "schwindel"),
    ("meder", "maeder"),
    ("wiedner", "widner"),
    ("lapis", "lapi"),
    ("richter", "richtern"),
    ("kuhnau", "kuhnou"),
)

_SURNAME_EQUIV: Dict[str, Tuple[str, ...]] = {}
for _grp in _SURNAME_EQUIV_GROUPS:
    for _tok in _grp:
        _SURNAME_EQUIV[_tok] = tuple(x for x in _grp if x != _tok)

# Homonymous 18th-century musical families where given names / initials distinguish composers
HOMONYMOUS_FAMILIES: Set[str] = {
    "bach", "haydn", "hayden", "graun", "benda", "stamitz", "stamiz", "stamic",
    "scarlatti", "mozart", "richter", "fasch", "martini", "schmidt", "schmid",
    "muller", "mueller", "hoffmann", "hofmann", "lange", "lang", "kleinknecht",
    "fischer", "wagner", "weber", "schulz", "becker", "keller", "abel",
    "quantz", "sammartini", "sanmartini", "gabrielli", "bononcini", "piccinni",
}

_NOBLE_PARTICLES = {
    "von", "van", "di", "de", "del", "della", "da", "du", "des", "le", "la",
    "conte", "baron", "barone", "graf", "marchese", "cavaliere", "cav",
    "sigr", "sig", "signor", "signore", "mr", "m", "monsieur", "herr", "d",
    "sr", "jr", "sen", "jun", "il", "lo",
}

# Canonical given-name normalization (German/Italian/French/English equivalents)
_GIVEN_CANON: Dict[str, str] = {
    "johann": "johann", "johannes": "johann", "giovanni": "johann", "jean": "johann", "john": "johann", "jan": "johann", "ioannes": "johann",
    "joseph": "joseph", "josef": "joseph", "giuseppe": "joseph",
    "carl": "carl", "karl": "carl", "carlo": "carl", "charles": "carl",
    "georg": "georg", "george": "georg", "giorgio": "georg", "georges": "georg",
    "friedrich": "friedrich", "frederic": "friedrich", "federico": "friedrich", "friderich": "friedrich", "friederich": "friedrich",
    "wilhelm": "wilhelm", "guglielmo": "wilhelm", "guillaume": "wilhelm", "william": "wilhelm",
    "heinrich": "heinrich", "enrico": "heinrich", "henri": "heinrich", "henry": "heinrich",
    "christian": "christian", "cristiano": "christian", "chretien": "christian",
    "christoph": "christoph", "christophe": "christoph", "cristoforo": "christoph",
    "franz": "franz", "francesco": "franz", "francois": "franz", "franciscus": "franz",
    "philipp": "philipp", "philippe": "philipp", "filippo": "philipp",
    "emanuel": "emanuel", "emanuele": "emanuel", "emmanuel": "emanuel",
    "sebastian": "sebastian", "sebastiano": "sebastian", "sebastien": "sebastian",
    "michael": "michael", "michele": "michael", "michel": "michael",
    "anton": "anton", "antonio": "anton", "antoine": "anton", "antonin": "anton",
    "gottlieb": "gottlieb", "gottfried": "gottfried", "gottlob": "gottlob",
    "adolf": "adolf", "adolph": "adolf", "adolfo": "adolf",
    "ludwig": "ludwig", "luigi": "ludwig", "louis": "ludwig",
    "lorenz": "lorenz", "lorenzo": "lorenz", "laurent": "lorenz",
    "alessandro": "alexander", "alexander": "alexander",
    "domenico": "domenico", "pietro": "peter", "peter": "peter", "pierre": "peter",
    "wolfgang": "wolfgang", "leopold": "leopold", "amadeus": "amadeus",
    "baptist": "baptist", "baptista": "baptist", "battista": "baptist",
    "ignaz": "ignaz", "ignazio": "ignaz", "ignace": "ignaz",
    "ernst": "ernst", "ernesto": "ernst",
    "august": "august", "augusto": "august", "auguste": "august",
    "ferdinand": "ferdinand", "ferdinando": "ferdinand",
    "aloys": "aloys", "alois": "aloys",
    "niccolo": "niccolo", "nicola": "niccolo", "nicolaus": "niccolo", "nikolaus": "niccolo",
    "paolo": "paul", "paul": "paul",
    "andrea": "andreas", "andreas": "andreas", "andre": "andreas",
}

# Remove apostrophes cleanly without splitting elisions ('l'amero' -> 'lamero', 'ch'io' -> 'chio')
_APOSTROPHE_TRANS = str.maketrans({"'": "", "’": "", "‘": "", "`": ""})
_PUNCT_TRANS = str.maketrans({c: " " for c in ".,;:?!\"()[]{}«»„“”/~*+=_\\|<>@#%^&"})

_TEXT_STOPWORDS = {
    "della", "delle", "dello", "nella", "nelle", "nello", "alla", "alle", "allo",
    "che", "non", "per", "con", "del", "dal", "nel", "sul", "tra", "fra", "una", "uno",
    "und", "der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "ich", "ist", "mit", "von", "auf",
    "les", "des", "que", "qui", "pour", "dans", "par", "sur", "est", "avec",
    "the", "and", "for", "with", "that", "from", "this",
}

_NON_SHELFMARK_RE = re.compile(
    r"^\s*(?:ohne\s+signatur|\[?\s*no\s+indication\s*\]?|s\.?\s*s\.?|sin\s+signatura|unnumbered|-+|—+)\s*$",
    re.IGNORECASE,
)

_BROOK_OR_BREITKOPF_RE = re.compile(r"\b(?:brookb|breitkopf)\b", re.IGNORECASE)
_EXPLICIT_ATTRIB_PROSE_RE = re.compile(
    r"\b("
    r"attributed\s+to|ascribed\s+to|formerly\s+ascribed|probably\s+by|composed\s+by|"
    r"zugeschrieben|zuschreib\w*|fälschlich\s+zugeschrieben|"
    r"auch\s+unter\s+dem\s+namen|"
    r"attribuito\s+ad?|probabilmente\s+di|falsamente\s+attribuito|"
    r"attribué\s+à|probablement\s+de|faussement\s+attribué|"
    r"przypisywany|připisováno|atribuido\s+a"
    r")\b",
    re.IGNORECASE,
)
_TEXT_ONLY_ATTRIB_RE = re.compile(
    r"\b(?:text|words|lyrics|libretto|poem|verse)\s+(?:has\s+been\s+|is\s+|was\s+)?(?:attributed|ascribed)\s+to\b",
    re.IGNORECASE,
)
_THEMATIC_CAT_RE = re.compile(
    r"\b(?:brookb|breitkopf|bwv|hwv|twv|tvwv|hob\.?|wq\.?|rv\s*\d|kv\.?|k\.\s*\d|"
    r"graunwv|fawv|gluckwv|qv\s*\d|payp|zscp|iesp|jens|leen|talal|hans|wotg|hedc|grof|"
    r"werw|tumw|herey|mh\s*\d|fuxwv|schw|br-(?:cpeb|wfb|jcb)|wev)\b",
    re.IGNORECASE,
)

# Unambiguous thematic-catalog prefixes -> canonical composer surname (prevents e.g. BWV on Anonymus
# from falsely marking a Werner query as ALREADY_NOTED_IN_RISM instead of ATTRIBUTION_CONFLICT)
_THEMATIC_CAT_OWNER = {
    "bwv": "bach",
    "wq": "bach",
    "br-cpeb": "bach",
    "br-wfb": "bach",
    "br-jcb": "bach",
    "hwv": "handel",
    "twv": "telemann",
    "tvwv": "telemann",
    "hob": "haydn",
    "mh": "haydn",
    "rv": "vivaldi",
    "kv": "mozart",
    "graunwv": "graun",
    "fawv": "fasch",
    "gluckwv": "gluck",
    "werw": "werner",
    "tumw": "tuma",
    "herey": "eybler",
    "fuxwv": "fux",
    "schw": "scheibe",
    "wev": "weber",
}

_VOCAL_STRONG_RE = re.compile(
    r"\b(coro|cori|ch[oöœ]r(?:e|es|o|i|us|al\w*)?|cantat\w*|messa|messe|missa\w*|mass(?:es)?|"
    r"motett\w*|motet\w*|aria|arie|soprano|soprani|sopr|discant[eo]|contralto|contr'alto|"
    r"alto\s+solo|tenore|basso\s+solo|singst\w*|"
    r"kyrie|gloria|credo|sanctus|agnus|te\s+deum|magnificat|stabat|"
    r"salve\s+regina|regina\s+c[oöa]?eli|ave\s+maria|ave\s+regina|alma\s+redemptoris|sub\s+tuum|"
    r"litani[aeæ]\w*|litany|vesper\w*|vespri|completor\w*|compieta|compline|offertor\w*|"
    r"gradual\w*|introit\w*|respons\w*|lamentat\w*|passio\w*|dixit\s+dominus|laudate|"
    r"beatus\s+vir|confitebor|nisi\s+dominus|laetatus|credidi|in\s+exitu|de\s+profundis|"
    r"tantum\s+ergo|veni\s+sancte|pange\s+lingua|dies\s+irae|gaudeamus|christus|miserere|"
    r"requiem|psalm\w*|salm[oi]|antiphon\w*|antifon\w*|hymn\w*|lied\w*|gesang|"
    r"herr\s+gott|qui\s+sedes|oratori\w*|componimento\s+sacro|recitat\w*|duetto\s+voc|"
    r"s\s*1|s\s*2)\b",
    re.IGNORECASE,
)

# Pure tempo / movement headings sometimes placed in 031$t or text_incipit on instrumental works
_NON_VOCAL_TEMPO_TEXT_RE = re.compile(
    r"^(?:allegr\w*|andant\w*|adagi\w*|prest\w*|larg\w*|moderat\w*|vivac\w*|menuett?\w*|minuett?\w*|"
    r"grav\w*|lent\w*|maestos\w*|spiritos\w*|scherz\w*|rondo|rond[oò]|finale|thema|tema|"
    r"introduz\w*|ouvert\w*|sinfonia|sonata|tempo\s+di\s+\w+|all\.?o|and\.?e)"
    r"(?:\s+(?:assai|molto|non\s+troppo|ma\s+non\s+troppo|con\s+\w+|di\s+\w+|moderato|grazioso|vivace|brio|moto|spiritoso))*\.?$",
    re.IGNORECASE,
)

# Case-sensitive RISM MARC 594/240 vocal part codes (uppercase S/A/T/B/V vs lowercase b=basso, vla=viola)
_RISM_VOCAL_CODE_RE = re.compile(
    r"(?:^|[,;\s|])(?:S|A|T|B|V)(?:\s+(?:solo|rip|coro)\b|\s*\(\d+\)|\s*,\s*(?:\d+|X\b|strings\b|orch\b|bc\b|vl\b|vla\b))"
)

_RISM_VROLE_VOCAL_RE = re.compile(
    r"^(?:S|A|T|B|V|Mezzo-S|Bar|Coro)(?:\b|\s*\d)"
)

# Context-aware "voce/voci/voix": singers in vocal/sacred catalogs, NOT "Sinfonia a 4 Voci" (= parts) or "Sotto voce"
_VOCE_TOKEN_RE = re.compile(r"(?<!sotto\s)\b(?:voce|voci|voix)\b(?!\s+rip\b)", re.IGNORECASE)
_INSTR_WORK_GENRE_RE = re.compile(
    r"\b(?:sinf\w*|symph\w*|concert(?:o|i|ino|one)|partit\w*|suit\w*|sonat\w*|sonatin\w*|"
    r"quart\w*|quattr\w*|quintett\w*|sestett\w*|trio\w*|ouvert\w*|divertim\w*|cassat\w*|"
    r"notturn\w*|intrad\w*|marci\w*|menuet\w*|polon\w*|sol[oi])\b",
    re.IGNORECASE,
)
_VARIATION_SET_RE = re.compile(r"\b(?:variaz\w*|variations?|var)\b", re.IGNORECASE)
_EXPLICIT_VOICE_RE = re.compile(
    r"\b(?:coro|cori|soprano|soprani|sopr|discant[eo]|contralto|contr'alto|alto\s+solo|"
    r"tenore|basso\s+solo|singst\w*|voci|voce|voix)\b",
    re.IGNORECASE,
)

_BASS_OR_INNER_ROLE_RE = re.compile(
    r"^(?:b|bc|b\.c\.|basso|bass|vlc|vc|vlne|cb|contrabasso|fag|fag\s*\d*|fg|bn|vla|va|vl\s*2|vln\s*2|cor\s*2|ob\s*2|fl\s*2)$",
    re.IGNORECASE,
)

_YEAR_IN_SLUG_RE = re.compile(r"(17\d{2})(?:_(\d{2}))?")


def encode_chrom_4grams(ivs: Sequence[int]) -> List[int]:
    if len(ivs) < 4:
        return []
    out: List[int] = []
    for i in range(len(ivs) - 3):
        a = max(-15, min(16, ivs[i])) + 15
        b = max(-15, min(16, ivs[i + 1])) + 15
        c = max(-15, min(16, ivs[i + 2])) + 15
        d = max(-15, min(16, ivs[i + 3])) + 15
        out.append((a << 15) | (b << 10) | (c << 5) | d)
    return out


def encode_diat_5grams(ivs: Sequence[int]) -> List[int]:
    if len(ivs) < 5:
        return []
    out: List[int] = []
    for i in range(len(ivs) - 4):
        a = max(-7, min(8, ivs[i])) + 7
        b = max(-7, min(8, ivs[i + 1])) + 7
        c = max(-7, min(8, ivs[i + 2])) + 7
        d = max(-7, min(8, ivs[i + 3])) + 7
        e = max(-7, min(8, ivs[i + 4])) + 7
        out.append((a << 16) | (b << 12) | (c << 8) | (d << 4) | e)
    return out


def _parse_int_csv(s: str) -> List[int]:
    if not s:
        return []
    return [int(x) for x in s.split(",") if x]


def _parse_float_csv(s: str) -> List[float]:
    if not s:
        return []
    return [float(x) for x in s.split(",") if x]


def _ascii_fold(s: str) -> str:
    if not s:
        return ""
    s2 = s.replace("ß", "ss").replace("ẞ", "ss")
    if s2.isascii():
        return s2.lower()
    return unicodedata.normalize("NFKD", s2).encode("ascii", "ignore").decode("ascii").lower()


def _expand_umlauts(s: str) -> str:
    """Expand German umlauts (ä->ae, ö->oe, ü->ue, ß->ss) and ASCII-fold."""
    if not s:
        return ""
    s2 = (
        s.replace("ä", "ae").replace("Ä", "ae")
        .replace("ö", "oe").replace("Ö", "oe")
        .replace("ü", "ue").replace("Ü", "ue")
        .replace("ß", "ss").replace("ẞ", "ss")
    )
    return _ascii_fold(s2)


def _interval_entropy(ivs: Sequence[int]) -> float:
    """Compute Shannon entropy (bits) of an interval sequence."""
    if not ivs:
        return 0.0
    n = len(ivs)
    counts = Counter(ivs)
    ent = 0.0
    for c in counts.values():
        p = c / n
        ent -= p * math.log2(p)
    return ent


def extract_breitkopf_year(item: dict) -> int:
    """Extract publication/composition year from catalog metadata or volume slug (default 1780)."""
    if isinstance(item.get("breitkopf_year"), int) and 1400 <= item["breitkopf_year"] <= 1950:
        return item["breitkopf_year"]
    src = item.get("source") if isinstance(item.get("source"), dict) else {}
    vol = str(item.get("volume") or src.get("volume") or item.get("tier") or "")
    m = _YEAR_IN_SLUG_RE.search(vol)
    if m:
        y1 = int(m.group(1))
        if m.group(2):
            y2 = (y1 // 100) * 100 + int(m.group(2))
            return max(y1, y2)
        return y1
    return 1780


def normalize_vocal_text(text: str) -> str:
    """Normalize 18th-century vocal lyrics / RISM 031$t incipits for matching.

    Collapses Breitkopf melisma syllable dashes (``Pe - - - no in`` -> ``peno in``),
    strips apostrophes without splitting elisions (``L'amerò`` -> ``lamero``),
    strips diacritics & trailing truncated-word hyphens, and normalizes whitespace.
    """
    if not text:
        return ""
    s = _ascii_fold(text)
    if "-" in s:
        s = re.sub(r"\s*-\s*(?:-\s*)+", "", s)
        s = re.sub(r"(?<=[a-z])\s+-\s+(?=[a-z])", "", s)
        s = re.sub(r"-(?=\s|$)", "", s)
        s = s.replace("-", " ")
    s = s.translate(_APOSTROPHE_TRANS)
    s = s.translate(_PUNCT_TRANS)
    return " ".join(s.split())


def _phonetic_word_key(word: str) -> str:
    """Light 18th-century spelling normalization for first-word vocal lookup."""
    w = word.lower()
    w = w.replace("y", "i").replace("ae", "e").replace("oe", "e").replace("ie", "i")
    if w.startswith("j"):
        w = "i" + w[1:]
    w = w.replace("uo", "o").replace("ph", "f").replace("th", "t")
    # Collapse double consonants
    w = re.sub(r"([bcdfghklmnpqrstvwxz])\1+", r"\1", w)
    return w


def extract_text_incipit(item: dict) -> str:
    """Extract vocal lyrics / text incipit from a Breitkopf entry dict."""
    return extract_text_incipit_from_record(item)


def text_incipit_similarity(query_text: str, target_text: str) -> float:
    """Compute similarity in [0.0, 1.0] between a Breitkopf vocal lyric and RISM 031$t."""
    qn = normalize_vocal_text(query_text)
    tn = normalize_vocal_text(target_text)
    if not qn or not tn:
        return 0.0

    qc = qn.replace(" ", "")
    tc = tn.replace(" ", "")
    shorter = min(len(qc), len(tc))
    if shorter >= 5:
        if qc == tc:
            return 1.0
        # Require word-boundary agreement (avoid 'salve' matching 'salveremo') while still
        # permitting Breitkopf melisma/elision joins ('pe no in' vs 'peno in vederti')
        if tn.startswith(qn + " ") or qn.startswith(tn + " "):
            return 1.0
        if (tc.startswith(qc) and len(qn.split()) >= 2 and (len(tc) == len(qc) or tn.replace(" ", "").startswith(qc))) or (
            qc.startswith(tc) and len(tn.split()) >= 2
        ):
            # Confirm the prefix ends at a word boundary in the longer string (or spans >= 8 chars)
            longer_str, short_c = (tn, qc) if len(tc) >= len(qc) else (qn, tc)
            # Walk longer_str counting non-space chars to see if short_c ends at a space/end
            non_sp = 0
            end_at_boundary = False
            for idx_c, ch in enumerate(longer_str):
                if ch != " ":
                    non_sp += 1
                    if non_sp == len(short_c):
                        end_at_boundary = (idx_c + 1 == len(longer_str)) or (longer_str[idx_c + 1] == " ")
                        break
            if end_at_boundary or shorter >= 8:
                return 1.0

    qt = list(dict.fromkeys(qn.split()))
    tt = list(dict.fromkeys(tn.split()))
    if not qt or not tt:
        return 0.0

    if len(qt) >= 2 and len(tt) >= len(qt):
        prefix_ok = True
        for idx, tok in enumerate(qt):
            t_tok = tt[idx]
            if idx == len(qt) - 1 and len(tok) >= 3:
                if not (t_tok.startswith(tok) or tok.startswith(t_tok)):
                    prefix_ok = False
                    break
            elif tok != t_tok and _phonetic_word_key(tok) != _phonetic_word_key(t_tok):
                prefix_ok = False
                break
        if prefix_ok:
            return 0.95

    t_set = set(tt)
    t_phon = {_phonetic_word_key(t) for t in tt}
    hits = 0
    for idx, tok in enumerate(qt):
        if tok in t_set or (len(tok) >= 4 and _phonetic_word_key(tok) in t_phon):
            hits += 1
        elif idx == len(qt) - 1 and len(tok) >= 3 and any(t.startswith(tok) for t in tt):
            hits += 1

    opening_match = (
        (qt[0] == tt[0])
        or (_phonetic_word_key(qt[0]) == _phonetic_word_key(tt[0]) and len(qt[0]) >= 3)
        or (len(qt[0]) >= 4 and tt[0].startswith(qt[0]))
    )
    content_hits = sum(
        1
        for tok in qt
        if len(tok) >= 3
        and (tok in t_set or _phonetic_word_key(tok) in t_phon or any(t.startswith(tok) for t in tt))
    )
    if not opening_match and content_hits < 2:
        return 0.0

    denom = max(min(len(qt), len(tt)), 1)
    ratio = hits / denom
    if opening_match and hits >= 2:
        return round(min(0.92, ratio), 3)
    if content_hits >= 2 and ratio >= 0.60:
        return round(min(0.85, ratio), 3)
    return 0.0


def build_inverted_index(
    db_path: Path = RISM_DIR / "rism.sqlite",
    out_dir: Path = RISM_DIR / "inv_index",
) -> dict:
    """Build CSR NumPy inverted indexes over all parsed RISM incipits (including grace-inclusive 4-grams)."""
    t0 = time.time()
    out_dir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    print("Pass 1/2: counting chromatic (+grace-inclusive) 4-grams and diatonic 5-grams...", flush=True)
    c_counts = np.zeros(CHROM_BUCKETS, dtype=np.uint32)
    d_counts = np.zeros(DIAT_BUCKETS, dtype=np.uint32)

    n_inc = 0
    for inc_id, chrom_s, diat_s, raw_chrom_s in cur.execute(
        "SELECT id, chrom_iv, diat_iv, raw_chrom_iv FROM incipits WHERE parse_ok=1 AND note_count>=5"
    ):
        n_inc += 1
        c_ivs = _parse_int_csv(chrom_s)
        d_ivs = _parse_int_csv(diat_s)
        c_set = set(encode_chrom_4grams(c_ivs))
        if raw_chrom_s and raw_chrom_s != chrom_s:
            c_set.update(encode_chrom_4grams(_parse_int_csv(raw_chrom_s)))
        for g in c_set:
            c_counts[g] += 1
        for g in set(encode_diat_5grams(d_ivs)):
            d_counts[g] += 1
        if n_inc % 400000 == 0:
            print(f"  Pass 1: {n_inc:,} incipits ({time.time()-t0:.1f}s)", flush=True)

    c_offsets = np.zeros(CHROM_BUCKETS + 1, dtype=np.uint64)
    np.cumsum(c_counts, out=c_offsets[1:])
    d_offsets = np.zeros(DIAT_BUCKETS + 1, dtype=np.uint64)
    np.cumsum(d_counts, out=d_offsets[1:])

    c_total = int(c_offsets[-1])
    d_total = int(d_offsets[-1])
    print(f"Allocating CSR arrays: chrom={c_total:,} postings, diat={d_total:,} postings", flush=True)

    c_postings = np.empty(c_total, dtype=np.uint32)
    d_postings = np.empty(d_total, dtype=np.uint32)
    c_cursor = c_offsets[:-1].copy()
    d_cursor = d_offsets[:-1].copy()

    print("Pass 2/2: populating postings...", flush=True)
    n_inc2 = 0
    for inc_id, chrom_s, diat_s, raw_chrom_s in cur.execute(
        "SELECT id, chrom_iv, diat_iv, raw_chrom_iv FROM incipits WHERE parse_ok=1 AND note_count>=5"
    ):
        n_inc2 += 1
        c_ivs = _parse_int_csv(chrom_s)
        d_ivs = _parse_int_csv(diat_s)
        c_set = set(encode_chrom_4grams(c_ivs))
        if raw_chrom_s and raw_chrom_s != chrom_s:
            c_set.update(encode_chrom_4grams(_parse_int_csv(raw_chrom_s)))
        for g in c_set:
            pos = c_cursor[g]
            c_postings[pos] = inc_id
            c_cursor[g] = pos + 1
        for g in set(encode_diat_5grams(d_ivs)):
            pos = d_cursor[g]
            d_postings[pos] = inc_id
            d_cursor[g] = pos + 1
        if n_inc2 % 400000 == 0:
            print(f"  Pass 2: {n_inc2:,} incipits ({time.time()-t0:.1f}s)", flush=True)

    conn.close()

    np.save(out_dir / "chrom_offsets.npy", c_offsets)
    np.save(out_dir / "chrom_postings.npy", c_postings)
    np.save(out_dir / "diat_offsets.npy", d_offsets)
    np.save(out_dir / "diat_postings.npy", d_postings)

    meta = {
        "index_version": 3,
        "n_indexed_incipits": n_inc,
        "chrom_postings": c_total,
        "diat_postings": d_total,
        "includes_raw_chrom_iv": True,
        "build_sec": round(time.time() - t0, 1),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Saved inverted index in {meta['build_sec']}s -> {out_dir}")
    return meta


def _local_align_intervals(
    q_chrom: Sequence[int],
    t_chrom: Sequence[int],
    q_diat: Sequence[int],
    t_diat: Sequence[int],
    q_dur: Sequence[float],
    t_dur: Sequence[float],
    max_target_len: int = 40,
) -> Tuple[float, float, int, int]:
    """Smith-Waterman local alignment over interval sequences + IOI duration ratios.

    Returns (norm_score, rhythm_sim, matched_len, start_offset_in_target).
    - Exact chromatic + diatonic match: +2.0
    - Diatonic match with +/-1 semitone (mode/accidental slip): +1.25
    - Close semitone (+/-1): +0.2
    - Mismatch: -1.6; Gap: -1.65
    """
    m, n = len(q_chrom), len(t_chrom)
    if m == 0 or n == 0:
        return 0.0, 0.0, 0, 0

    n = min(n, max_target_len)
    H = [[0.0] * (n + 1) for _ in range(m + 1)]
    B = [[0] * (n + 1) for _ in range(m + 1)]  # 0=stop, 1=diag, 2=up, 3=left

    best_score = 0.0
    best_i, best_j = 0, 0

    for i in range(1, m + 1):
        qc = q_chrom[i - 1]
        qd = q_diat[i - 1] if i - 1 < len(q_diat) else 99
        qr = q_dur[i - 1] if i - 1 < len(q_dur) else 0.0
        for j in range(1, n + 1):
            tc = t_chrom[j - 1]
            td = t_diat[j - 1] if j - 1 < len(t_diat) else -99
            tr = t_dur[j - 1] if j - 1 < len(t_dur) else 0.0

            if qc == tc and qd == td:
                sub = 2.0
            elif qc == tc:
                sub = 1.8
            elif qd == td and abs(qc - tc) <= 1:
                sub = 1.25
            elif abs(qc - tc) == 1:
                sub = 0.2
            else:
                sub = -1.6

            if sub > 0:
                rdiff = abs(qr - tr)
                if rdiff <= 0.15:
                    sub += 0.45
                elif rdiff <= 0.6:
                    sub += 0.1
                else:
                    sub -= 0.25

            d = H[i - 1][j - 1] + sub
            u = H[i - 1][j] - 1.65
            l = H[i][j - 1] - 1.65
            best = 0.0
            bt = 0
            if d > best:
                best, bt = d, 1
            if u > best:
                best, bt = u, 2
            if l > best:
                best, bt = l, 3
            H[i][j] = best
            B[i][j] = bt
            if best > best_score:
                best_score = best
                best_i, best_j = i, j

    ci, cj = best_i, best_j
    diag_steps = 0
    rhythm_hits = 0.0
    while ci > 0 and cj > 0 and B[ci][cj] != 0:
        move = B[ci][cj]
        if move == 1:
            diag_steps += 1
            if ci - 1 < len(q_dur) and cj - 1 < len(t_dur):
                rdiff = abs(q_dur[ci - 1] - t_dur[cj - 1])
                if rdiff <= 0.15:
                    rhythm_hits += 1.0
                elif rdiff <= 0.6:
                    rhythm_hits += 0.5
            ci -= 1
            cj -= 1
        elif move == 2:
            ci -= 1
        else:
            cj -= 1

    # Avoid short-target denominator inflation: normalize by min(m, n) when target is >= query,
    # and softly penalize when target is much shorter than query (using geometric blend).
    eff_denom = float(m) if n >= m else math.sqrt(float(m * n))
    max_possible = 2.45 * max(eff_denom, 1.0)
    norm_score = min(1.0, best_score / max(max_possible, 1.0))
    rhythm_sim = rhythm_hits / max(diag_steps, 1)
    return norm_score, rhythm_sim, diag_steps, cj


def _normalize_meter(ts: str) -> str:
    s = (ts or "").strip().lower().replace(" ", "")
    if s in ("c", "4/4", "4/4.", "c."):
        return "4/4"
    if s in ("c/", "2/2", "¢", "2/1", "c|"):
        return "2/2"
    return s


def _meter_bonus(q_ts: str, t_ts: str) -> float:
    qm, tm = _normalize_meter(q_ts), _normalize_meter(t_ts)
    if not qm or not tm:
        return 0.0
    if qm == tm:
        return 0.08
    equiv = {
        ("4/4", "2/2"), ("2/2", "4/4"),
        ("3/4", "3/8"), ("3/8", "3/4"),
        ("2/4", "4/4"), ("4/4", "2/4"),
        ("2/4", "2/2"), ("2/2", "2/4"),
    }
    if (qm, tm) in equiv:
        return 0.03
    return -0.04


def _keysig_bonus(q_ks: str, t_ks: str) -> float:
    if q_ks is None or t_ks is None:
        return 0.0
    qk = infer_key_from_sig(q_ks)
    tk = infer_key_from_sig(t_ks)
    if qk == tk:
        return 0.07
    return 0.0


def _classify_scoring_family(scoring: str, voice_role: str = "", title: str = "", text_incipit: str = "") -> str:
    """Map Breitkopf/catalog or RISM instrumentation strings into broad compatible families."""
    ti = (text_incipit or "").strip()
    if len(ti) >= 3 and not _NON_VOCAL_TEMPO_TEXT_RE.match(ti):
        return "vocal"
    raw_meta = f" {scoring or ''} | {title or ''} "
    raw_all = f" {scoring or ''} | {voice_role or ''} | {title or ''} "
    # Apply case-sensitive RISM vocal part codes ONLY to structured scoring and semicolon-delimited
    # uniform_title scoring segments (never free-text title prose like "Sonata in B, 2 vl")
    ut_scoring_parts = [seg.strip() for seg in (title or "").split(";") if seg.strip()][1:]
    structured_scoring = f" {scoring or ''} | {' ; '.join(ut_scoring_parts)} "
    if _RISM_VOCAL_CODE_RE.search(structured_scoring):
        return "vocal"
    if voice_role and _RISM_VROLE_VOCAL_RE.match(voice_role.strip()):
        return "vocal"
    if _VOCAL_STRONG_RE.search(raw_all):
        # Do not classify instrumental "Aria con Variazioni" for keyboard/flute/violin as vocal
        if not (_VARIATION_SET_RE.search(raw_meta) and not _EXPLICIT_VOICE_RE.search(raw_meta)):
            return "vocal"
    if _VOCE_TOKEN_RE.search(raw_meta) and not _INSTR_WORK_GENRE_RE.search(raw_meta):
        return "vocal"
    # Classify instrumental families from work-level scoring/title only (not incipit voice_role,
    # since vocal/sacred ritornellos very often encode vl 1 on unscored/untitled RISM records)
    txt = raw_meta.lower()
    if re.search(r"\b(harpa|harp|hp|arpe)\b", txt):
        return "harp"
    if re.search(r"\b(cemb\w*|clav\w*|klav\w*|pf|org|keyb\w*|hpcd|piano|fortepiano)\b", txt):
        if re.search(r"\b(concert\w*|viol\w*|vl|orch|fl|flaut\w*|ob|cor)\b", txt):
            return "keyboard_ensemble"
        return "keyboard_solo"
    if re.search(r"\b(sinf\w*|symph\w*|ouvert\w*|orch|partit\w*)\b", txt):
        return "orchestral"
    if re.search(r"\b(flaut\w*|fl|ob|oboe|cl|fag|cor|travers\w*|clar\w*)\b", txt):
        if re.search(r"\b(vl\s*1|vl\s*2|violino|vla)\b", txt) and re.search(r"\b(cor|ob)\b", txt):
            return "orchestral"
        return "wind"
    if re.search(r"\b(quart\w*|quattri|viol\w*|vl|vla|vlc)\b", txt):
        return "string"
    return "unknown"


def _is_cross_genre_vocal_mismatch(q_family: str, t_family: str) -> bool:
    if not q_family or q_family == "unknown" or not t_family or t_family == "unknown":
        return False
    return (q_family == "vocal") != (t_family == "vocal")


def _scoring_bonus(
    q_family: str,
    t_scoring: str,
    t_voice: str,
    t_title: str,
    t_text: str = "",
) -> float:
    if not q_family or q_family == "unknown":
        return 0.0
    tf = _classify_scoring_family(t_scoring, t_voice, t_title, t_text)
    if tf == "unknown":
        return 0.0
    if q_family == tf:
        return 0.09
    close_pairs = {
        ("wind", "string"), ("string", "wind"),
        ("keyboard_solo", "keyboard_ensemble"), ("keyboard_ensemble", "keyboard_solo"),
        ("keyboard_ensemble", "string"), ("string", "keyboard_ensemble"),
        ("keyboard_ensemble", "orchestral"), ("orchestral", "keyboard_ensemble"),
        ("string", "orchestral"), ("orchestral", "string"),
        ("wind", "orchestral"), ("orchestral", "wind"),
        ("harp", "keyboard_solo"), ("keyboard_solo", "harp"),
    }
    if (q_family, tf) in close_pairs:
        return 0.02
    # Hard penalty for cross-genre instrumental <-> vocal/sacred collisions
    if _is_cross_genre_vocal_mismatch(q_family, tf):
        return -0.25
    return -0.02


def _voice_role_penalty(q_clef: str, q_instr: str, t_voice: str, t_clef: str) -> float:
    """Penalize cross-register collisions (treble query vs bass part, or bass query vs pure treble)."""
    qc = (q_clef or "").strip().upper()
    tc = (t_clef or "").strip().upper()
    qi = (q_instr or "").lower()
    tv = (t_voice or "").strip()
    if qc in ("G-2", "G-1", "C-1") and not re.search(r"\b(cello|violoncello|basso|fagott|viola|contrab)\b", qi):
        if tv and _BASS_OR_INNER_ROLE_RE.match(tv):
            return -0.10
        if tc.startswith("F") and (not tv or tv.lower() in ("org", "organo", "keyb", "b")):
            return -0.06
    elif qc.startswith("F"):
        if tc in ("G-2", "G-1", "C-1") and not (tv and _BASS_OR_INNER_ROLE_RE.match(tv)):
            return -0.10
    return 0.0


def check_chronological_plausibility(
    breitkopf_year: int,
    composer_birth: Optional[int] = None,
    composer_death: Optional[int] = None,
    date_min: Optional[int] = None,
    date_max: Optional[int] = None,
    brook_ref: str = "",
    era_min: Optional[int] = None,
    era_max: Optional[int] = None,
    query_composer_birth: Optional[int] = None,
    query_composer_death: Optional[int] = None,
) -> Tuple[bool, str]:
    """Return (is_plausible, reason). Rejects chronologically impossible attributions/sources.

    In default Breitkopf 18th-century mode (when era/query_composer bounds are omitted):
    - Composer born after breitkopf_year + 5 -> impossible
    - Source clearly dated >= 1830 without 18th-c evidence -> impossible
    - Source clearly dated < 1680 or composer died < 1670 -> impossible

    In multi-era mode (when era_min/era_max/query_composer_birth/query_composer_death are supplied,
    e.g. Werkverzeichnisse, Renaissance JRP, 17th-c. French Baroque, or 19th-c. catalogs):
    - Rejects target composers born after eff_max or dead well before eff_min, and sources
      clearly predating eff_min, while allowing later 19th-c. monastic copies of earlier composers.
    """
    if (
        era_min is not None
        or era_max is not None
        or query_composer_birth is not None
        or query_composer_death is not None
    ):
        eff_min = era_min if era_min is not None else (
            (query_composer_birth + 10) if query_composer_birth is not None else 1400
        )
        eff_max = era_max if era_max is not None else (
            (query_composer_death + 15) if query_composer_death is not None else 1920
        )
        if composer_birth is not None and composer_birth > eff_max:
            return False, f"composer born {composer_birth} > query era_max {eff_max}"
        if composer_death is not None and composer_death < eff_min - 60:
            return False, f"composer died {composer_death} < query era_min {eff_min}-60"
        if date_max is not None and date_max < eff_min - 15:
            return False, f"source date_max {date_max} < query era_min {eff_min}-15"
        if date_min is not None and date_min > max(eff_max + 120, 1920):
            return False, f"source date_min {date_min} > upper cap {max(eff_max + 120, 1920)}"
        return True, ""

    if composer_birth is not None and composer_birth > breitkopf_year + 5:
        return False, f"composer born {composer_birth} > Breitkopf {breitkopf_year}+5"
    if composer_death is not None and composer_death < 1670:
        return False, f"composer died {composer_death} < 1670"
    if date_max is not None and date_max < 1680:
        return False, f"source date_max {date_max} < 1680"
    if date_min is not None and date_min >= 1830:
        has_18c_evidence = bool(brook_ref) or (
            composer_death is not None and composer_death < 1830
        ) or (
            composer_birth is not None and composer_birth <= 1765
        )
        if not has_18c_evidence:
            return False, f"source date_min {date_min} >= 1830 without 18th-c composer evidence"
    return True, ""


def is_strong_candidate(match: dict, n_docs: int = 2_100_000) -> bool:
    """Calibrated Matcher v3 quality floor evaluated strictly on unboosted base_score.

    Closes v2 loopholes:
    - Enforces query-relative coverage (match_len / max(qlen, 1) >= 0.65) at ALL lengths.
    - Removes the rhythm_sim == 0.0 bypass (requires rhythm_sim >= 0.60 at align >= 0.82,
      or rhythm_sim >= 0.50 at align >= 0.92).
    - Requires start_offset <= 1 for instrumental candidates.
    - Hard-vetoes contradictory vocal lyrics, cross-genre vocal<->instrumental mismatches,
      and chronologically impossible sources/composers.
    - Evaluates score floor on unboosted base_score (set_boost cannot promote weak hits!).
    """
    if match.get("chronologically_impossible"):
        return False
    if match.get("has_contradictory_lyrics"):
        return False
    if match.get("cross_genre_mismatch"):
        return False

    al = float(match.get("align_score", 0.0))
    rhy = float(match.get("rhythm_sim", 0.0))
    # Always use unboosted base_score so set_boost alone can NEVER promote a below-floor hit!
    sc = float(match.get("base_score", match.get("score", 0.0)))
    qlen = int(match.get("query_len", 0))
    mlen = int(match.get("match_len", 0))
    start_off = int(match.get("start_offset", 0))
    text_sim = float(match.get("text_sim", 0.0))

    # Vocal text-incipit path (including short 2-note messa di voce queries & post-ritornello entries)
    if text_sim >= 0.65:
        if qlen < 4:
            if (qlen == 0 or al >= 0.70) and sc >= 0.80:
                return True
        elif al >= 0.68 and sc >= STRONG_SCORE_MIN:
            return True

    if qlen < 4:
        return False

    # Instrumental discovery offset cap: bar-1/pickup alignment only
    if start_off > STRONG_MAX_OFFSET_INSTRUMENTAL:
        return False

    # Enforce query-relative coverage at ALL lengths (no mlen >= 7 loophole!)
    cov = mlen / max(qlen, 1)
    if sc < STRONG_SCORE_MIN or cov < STRONG_MIN_COVERAGE:
        return False

    # Require genuine rhythmic agreement (no rhythm_sim == 0.0 bypass!)
    rhythm_ok = (al >= STRONG_ALIGN_HIGH and rhy >= STRONG_RHYTHM_HIGH_ALIGN) or (
        al >= STRONG_ALIGN_MIN and rhy >= STRONG_RHYTHM_MIN
    )
    if not rhythm_ok:
        return False

    return True


def compute_confidence_tier(
    cluster: dict,
    bucket: str,
    strong_cluster_count: int = 1,
    rival_margin: float = 1.0,
    n_docs: int = 2_100_000,
) -> str:
    """Assign decoy-FDR-calibrated confidence tier: TIER_A_HIGH, TIER_B_REVIEW, or TIER_C_LOW."""
    if bucket in (BUCKET_UNMATCHED, BUCKET_AMBIGUOUS_FORMULA):
        return TIER_C_LOW
    if not cluster or not cluster.get("is_strong"):
        return TIER_C_LOW

    rep = cluster.get("representative") or {}
    al = float(rep.get("align_score", cluster.get("align_score", 0.0)))
    rhy = float(rep.get("rhythm_sim", cluster.get("rhythm_sim", 0.0)))
    qlen = int(rep.get("query_len", 0))
    mlen = int(rep.get("match_len", 0))
    cov = mlen / max(qlen, 1)
    start_off = int(rep.get("start_offset", 0))
    text_sim = float(cluster.get("text_sim", rep.get("text_sim", 0.0)))
    idf = float(rep.get("ngram_idf", cluster.get("ngram_idf", 0.0)))
    q_distinct = int(rep.get("query_distinct_intervals", 3))
    w_count = int(cluster.get("witness_count", 1))
    same_key = bool(rep.get("same_key", True))

    # Scale IDF threshold softly for tiny synthetic test DBs (<10k docs)
    idf_scale = min(1.0, math.log(max(n_docs, 10)) / math.log(2_100_000.0))

    # Strong vocal lyric + melody confirmation -> TIER_A_HIGH
    if text_sim >= 0.70 and al >= 0.75 and not rep.get("has_contradictory_lyrics"):
        return TIER_A_HIGH

    # High-specificity melodic path (calibrated to < 5% decoy FDR!)
    min_idf_a = 42.0 * idf_scale
    min_idf_a_multi = 34.0 * idf_scale
    if (
        mlen >= 7
        and cov >= 0.82
        and al >= 0.90
        and rhy >= 0.78
        and start_off <= 1
        and q_distinct >= 3
        and (strong_cluster_count <= 2 or rival_margin >= 0.08)
    ):
        if idf >= min_idf_a:
            return TIER_A_HIGH
        if idf >= min_idf_a_multi and (w_count >= 2 or (same_key and al >= 0.95 and rhy >= 0.85)):
            return TIER_A_HIGH

    # Also allow very clean 6-interval exact-match multi-witness hits in same key with high IDF
    if (
        mlen >= 6
        and cov >= 0.90
        and al >= 0.96
        and rhy >= 0.88
        and start_off == 0
        and q_distinct >= 3
        and same_key
        and w_count >= 2
        and idf >= 36.0 * idf_scale
        and (strong_cluster_count <= 2 or rival_margin >= 0.10)
    ):
        return TIER_A_HIGH

    return TIER_B_REVIEW


def is_breitkopf_anonymo(item: dict) -> bool:
    """Return True if the Breitkopf catalogue entry itself is listed as Anonymo."""
    meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
    raw = str(item.get("composer") or meta.get("composer_norm") or meta.get("composer_raw") or "").strip()
    low = _ascii_fold(raw)
    if low in _BREITKOPF_ANON_NAMES:
        return True
    if "anonymo" in low or "anonymus" in low or "anonymous" in low:
        return True
    return False


def _extract_surname_and_given(name: str) -> Tuple[str, List[str], List[str]]:
    """Parse a composer string into (surname_clean, given_initials, given_full_canon_names).

    Handles both 'Surname, Given Names' and 'G. F. Surname' / 'Carl Philipp Emanuel Bach' /
    'D'Hannonville' / 'von Dittersdorf' / 'Benevento, Conte'.
    """
    if not name:
        return "", [], []
    # Remove parenthetical lifespan/qualifiers if present
    cleaned = re.sub(r"\([^)]*\)", " ", name).strip()
    cleaned = re.sub(r"\d{3,4}\s*[-–]?\s*\d{0,4}", " ", cleaned).strip()
    if not cleaned:
        return "", [], []

    def _tokenize(seg: str) -> List[str]:
        s = _expand_umlauts(seg)
        # Strip d' prefix into standalone d particle -> 'd hannonville' -> strip 'd'
        s = re.sub(r"\bd['’`]\s*", "d ", s)
        s = re.sub(r"[^a-z\s]", " ", s)
        return [t for t in s.split() if t]

    if "," in cleaned:
        left, right = cleaned.split(",", 1)
        s_toks = [t for t in _tokenize(left) if t not in _NOBLE_PARTICLES]
        g_toks = [t for t in _tokenize(right) if t not in _NOBLE_PARTICLES]
        surname = s_toks[-1] if s_toks else ""
    else:
        toks = _tokenize(cleaned)
        # Keep non-particle tokens
        non_p = [t for t in toks if t not in _NOBLE_PARTICLES]
        if not non_p:
            return "", [], []
        if len(non_p) == 1:
            surname = non_p[0]
            g_toks = []
        else:
            # Handle "Rinaldo di Capua" where "di" separates given from toponym
            if len(toks) >= 3 and toks[-2] in ("di", "da", "della") and len(toks[0]) > 2:
                surname = toks[0]
                g_toks = []
            else:
                surname = non_p[-1]
                g_toks = non_p[:-1]

    inits: List[str] = []
    fulls: List[str] = []
    for gt in g_toks:
        canon = _GIVEN_CANON.get(gt, gt)
        if len(gt) == 1:
            inits.append(gt)
        else:
            inits.append(canon[0])
            fulls.append(canon)
    return surname, inits, fulls


def _given_names_contradict(
    b_inits: Sequence[str],
    b_fulls: Sequence[str],
    r_inits: Sequence[str],
    r_fulls: Sequence[str],
) -> bool:
    """Return True if Breitkopf and RISM given names/initials clearly identify different family members."""
    if not b_inits or not r_inits:
        return False

    # Normalize initial aliases (k->c, i->j for Johann/Ioannes)
    def norm_i(c: str) -> str:
        if c == "k":
            return "c"
        if c == "i":
            return "j"
        return c

    bi = [norm_i(x) for x in b_inits]
    ri = [norm_i(x) for x in r_inits]
    bf = set(b_fulls)
    rf = set(r_fulls)

    # Shared canonical full name (excluding generic 'johann' when a second distinguishing full name contradicts)
    shared_full = bf & rf
    if shared_full - {"johann"}:
        return False

    # If both have non-johann full names that are completely disjoint (e.g. Joseph vs Michael, Franz vs Georg)
    bf_dist = bf - {"johann"}
    rf_dist = rf - {"johann"}
    if bf_dist and rf_dist and bf_dist.isdisjoint(rf_dist):
        return True

    # Subset check on initials (e.g. 'J.' vs 'J. C.', or 'G. F.' vs 'Georg Friedrich')
    bi_set, ri_set = set(bi), set(ri)
    if bi_set <= ri_set or ri_set <= bi_set:
        return False

    # Completely disjoint initials (e.g. J.S. vs C.P.E., C.P.E. vs W.F., J.G. vs C.H., J. vs M.)
    if bi_set.isdisjoint(ri_set):
        return True

    # Both specify >= 2 initials and their distinguishing (non-'j') initials disagree
    # e.g. J.C. vs J.M., J.C. vs J.S., C.P.E. vs J.C.
    bi_dist = bi_set - {"j"}
    ri_dist = ri_set - {"j"}
    if len(bi) >= 2 and len(ri) >= 2:
        if bi_dist and ri_dist and bi_dist.isdisjoint(ri_dist):
            return True
        # e.g. C.P.E. (c,p,e) vs J.C. (j,c): neither is a subset and 2+ initials differ
        if len(bi_set - ri_set) >= 2 or (len(bi_set - ri_set) >= 1 and len(ri_set - bi_set) >= 1):
            # Make sure it's not just 'G. A. Graun' (2 initials) where only 1 differs vs single-given
            if ("j" in ri_set and "j" not in bi_set and len(bi_dist - ri_dist) >= 1) or (
                "j" in bi_set and "j" not in ri_set and len(ri_dist - bi_dist) >= 1
            ):
                return True
            if bi_dist and ri_dist and not (bi_dist <= ri_dist or ri_dist <= bi_dist):
                return True

    return False


def derive_composer_aliases(item: dict) -> List[str]:
    """Derive surname/alias match tokens (with umlaut expansion & orthography variants) for a Breitkopf entry."""
    if is_breitkopf_anonymo(item):
        return []
    meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
    aliases: List[str] = []
    raw_aliases = item.get("composer_aliases")
    if not isinstance(raw_aliases, list):
        raw_aliases = meta.get("composer_aliases") if isinstance(meta.get("composer_aliases"), list) else []
    for a in raw_aliases:
        if isinstance(a, str) and a.strip():
            aliases.append(a.strip())

    cname = str(item.get("composer") or meta.get("composer_norm") or meta.get("composer_raw") or "").strip()
    if cname:
        surname, _, _ = _extract_surname_and_given(cname)
        if surname and surname not in [a.lower() for a in aliases]:
            aliases.append(surname)
        # Also add ASCII-folded surname without umlaut expansion (e.g. 'bohme' alongside 'boehme')
        if "," in cname:
            raw_sn = _ascii_fold(cname.split(",", 1)[0]).strip()
            raw_sn = re.sub(r"\bd['’`]\s*", "", raw_sn)
            sn_parts = [p for p in re.findall(r"[a-z]+", raw_sn) if p not in _NOBLE_PARTICLES]
            if sn_parts:
                aliases.append(sn_parts[-1])

    expanded: List[str] = []
    seen: Set[str] = set()
    for a in aliases:
        for form in (_expand_umlauts(a), _ascii_fold(a)):
            # Strip particles like "d'" or "von "
            fclean = re.sub(r"\bd['’`]\s*", "", form).strip()
            toks = [t for t in re.findall(r"[a-z]+", fclean) if t not in _NOBLE_PARTICLES]
            candidates = [fclean] if fclean and " " not in fclean else []
            if toks:
                candidates.append(toks[-1])
            for cand in candidates:
                if cand and cand not in seen:
                    expanded.append(cand)
                    seen.add(cand)
                for eq in _SURNAME_EQUIV.get(cand, ()):
                    if eq not in seen:
                        expanded.append(eq)
                        seen.add(eq)
    return expanded


def composer_matches_rism_detailed(
    expected_aliases: Sequence[str],
    rism_composer: str,
    query_composer: str = "",
) -> Tuple[bool, str]:
    """Person-level composer matching returning (is_match, status).

    Status values:
      - 'EXACT_MATCH': surname + compatible given names (or non-homonymous surname)
      - 'SURNAME_ONLY': surname matched, at least one side lacked given name
      - 'FUZZY_MATCH': controlled fuzzy surname match (>=0.88) with compatible given names
      - 'INTRA_FAMILY_CONFLICT': same surname (e.g. Bach/Haydn/Graun/Benda), CONTRADICTING given names!
      - 'NO_MATCH': different composer
    """
    if not rism_composer or (not expected_aliases and not query_composer):
        return False, "NO_MATCH"

    rc_fold = _ascii_fold(rism_composer)
    rc_uml = _expand_umlauts(rism_composer)
    r_surname, r_inits, r_fulls = _extract_surname_and_given(rism_composer)
    q_surname, q_inits, q_fulls = _extract_surname_and_given(query_composer) if query_composer else ("", [], [])

    aliases_clean: List[str] = []
    seen_a: Set[str] = set()
    for a in list(expected_aliases) + ([q_surname] if q_surname else []):
        for form in (_expand_umlauts(a), _ascii_fold(a)):
            af = form.strip()
            if af and af not in seen_a:
                aliases_clean.append(af)
                seen_a.add(af)
            for eq in _SURNAME_EQUIV.get(af, ()):
                if eq not in seen_a:
                    aliases_clean.append(eq)
                    seen_a.add(eq)

    surname_hit = False
    match_kind = "EXACT_MATCH"

    for af in aliases_clean:
        if len(af) < 2:
            continue
        pat = rf"(?<![a-z]){re.escape(af)}(?![a-z])"
        if re.search(pat, rc_fold) or re.search(pat, rc_uml):
            surname_hit = True
            break

    # Controlled fuzzy surname fallback (ratio >= 0.88, len >= 5, same first letter)
    if not surname_hit and r_surname and len(r_surname) >= 5:
        for af in aliases_clean:
            if len(af) >= 5 and af[0] == r_surname[0] and abs(len(af) - len(r_surname)) <= 2:
                if SequenceMatcher(None, af, r_surname).ratio() >= 0.88:
                    # Only accept fuzzy surname if given names don't contradict
                    if not _given_names_contradict(q_inits, q_fulls, r_inits, r_fulls):
                        surname_hit = True
                        match_kind = "FUZZY_MATCH"
                        break

    if not surname_hit:
        return False, "NO_MATCH"

    # Given-name / initial disambiguation
    if q_inits and r_inits:
        if _given_names_contradict(q_inits, q_fulls, r_inits, r_fulls):
            # Enforce intra-family conflict strictly on homonymous families or clear full-name clashes
            is_hom = (
                r_surname in HOMONYMOUS_FAMILIES
                or q_surname in HOMONYMOUS_FAMILIES
                or any(a in HOMONYMOUS_FAMILIES for a in aliases_clean)
            )
            if is_hom or (q_fulls and r_fulls and set(q_fulls).isdisjoint(set(r_fulls))):
                return False, "INTRA_FAMILY_CONFLICT"
        return True, match_kind

    return True, "SURNAME_ONLY"


def composer_matches_rism(
    expected_aliases: Sequence[str],
    rism_composer: str,
    query_composer: str = "",
) -> bool:
    """Accent-insensitive, umlaut-aware, word-boundary-safe composer match check."""
    ok, _ = composer_matches_rism_detailed(expected_aliases, rism_composer, query_composer=query_composer)
    return ok


def parse_added_composers(witness: dict) -> List[Tuple[str, str]]:
    """Return list of (composer_name, qualifier) from structured added_composers (700$4=cmp|att)."""
    out: List[Tuple[str, str]] = []
    raw = str(witness.get("added_composers") or "").strip()
    if raw:
        for seg in raw.split(";"):
            seg = seg.strip()
            if not seg:
                continue
            if "|" in seg:
                name, qual = seg.split("|", 1)
                out.append((name.strip(), qual.strip()))
            else:
                out.append((seg, ""))
    return out


def _match_interval_vectors(m: dict) -> Tuple[List[int], List[int], List[float]]:
    """Extract (chrom_iv, diat_iv, dur_ratios) from a match dict, parsing pae_raw if needed."""
    c = m.get("chrom_iv")
    d = m.get("diat_iv")
    r = m.get("dur_ratios")
    if isinstance(c, list) and isinstance(d, list) and isinstance(r, list):
        return c, d, r
    if isinstance(c, str):
        return _parse_int_csv(c), _parse_int_csv(d or ""), _parse_float_csv(r or "")
    pae = m.get("pae_raw", "")
    if pae:
        feats = parse_pae(
            pae,
            clef=m.get("clef", "G-2"),
            key_sig=m.get("key_sig", ""),
            time_sig=m.get("time_sig", ""),
        ).to_features()
        return feats["chromatic_intervals"], feats["diatonic_intervals"], feats["duration_ratios"]
    return [], [], []


def _same_composer_pair(w1: dict, w2: dict) -> bool:
    c1 = (w1.get("composer") or "").strip()
    c2 = (w2.get("composer") or "").strip()
    if not c1 or not c2 or w1.get("is_anonymus") or w2.get("is_anonymus"):
        return True  # Anonymus doesn't count as a conflicting named composer
    s1, _, _ = _extract_surname_and_given(c1)
    if not s1:
        return True
    return composer_matches_rism([s1], c2, query_composer=c1)


def _same_work_witness(rep: dict, cand: dict) -> bool:
    """Decide whether two RISM matches represent witnesses of the same musical work.

    Prevents cliché mega-clustering by refusing to merge two witnesses carrying
    different ascertained named composers unless alignment >= 0.96, rhythm >= 0.85,
    and high melodic specificity (distinct intervals >= 3 & high IDF).
    """
    if rep.get("rism_id") and rep.get("rism_id") == cand.get("rism_id"):
        m1 = str(rep.get("movement") or "").split(".")[0]
        m2 = str(cand.get("movement") or "").split(".")[0]
        if not m1 or not m2 or m1 == m2:
            return True

    rep_strong = bool(rep.get("is_strong_candidate", is_strong_candidate(rep)))
    cand_strong = bool(cand.get("is_strong_candidate", is_strong_candidate(cand)))
    if rep_strong != cand_strong:
        return False

    a_off = max(0, int(rep.get("start_offset", 0)))
    b_off = max(0, int(cand.get("start_offset", 0)))
    if abs(a_off - b_off) > 2:
        return False

    if rep.get("time_sig") and cand.get("time_sig"):
        if _meter_bonus(rep["time_sig"], cand["time_sig"]) < 0.0:
            return False

    ac_full, ad_full, ar_full = _match_interval_vectors(rep)
    bc_full, bd_full, br_full = _match_interval_vectors(cand)

    ac = ac_full[a_off : a_off + 20]
    ad = ad_full[a_off : a_off + 20]
    ar = ar_full[a_off : a_off + 20]
    bc = bc_full[b_off : b_off + 20]
    bd = bd_full[b_off : b_off + 20]
    br = br_full[b_off : b_off + 20]

    min_len = min(len(ac), len(bc))
    max_len = max(len(ac), len(bc))
    if min_len == 0:
        t1, t2 = rep.get("text_incipit", ""), cand.get("text_incipit", "")
        return bool(t1 and t2 and text_incipit_similarity(t1, t2) >= 0.80)

    if min_len < 5:
        if max_len <= 6 and ac[:min_len] == bc[:min_len]:
            t1, t2 = rep.get("text_incipit", ""), cand.get("text_incipit", "")
            if t1 and t2:
                return text_incipit_similarity(t1, t2) >= 0.70
            if not _same_composer_pair(rep, cand):
                return False
            return infer_key_from_sig(rep.get("key_sig", "")) == infer_key_from_sig(cand.get("key_sig", ""))
        return False

    if min_len < 7 and (min_len / max(max_len, 1)) < 0.55:
        return False

    pair_al, pair_rhy, pair_len, pair_off = _local_align_intervals(ac, bc, ad, bd, ar, br)
    if pair_off > 2:
        return False

    # Guard against merging two DIFFERENT named composers on clichés / short motifs!
    diff_named = (
        not rep.get("is_anonymus")
        and not cand.get("is_anonymus")
        and bool((rep.get("composer") or "").strip())
        and bool((cand.get("composer") or "").strip())
        and not _same_composer_pair(rep, cand)
    )
    if diff_named:
        distinct_iv = len(set(ac[: min(min_len, 10)]))
        min_idf = min(float(rep.get("ngram_idf", 0.0)), float(cand.get("ngram_idf", 0.0)))
        if not (
            pair_al >= 0.96
            and pair_rhy >= 0.85
            and pair_len >= min(min_len, 8)
            and min_len >= 7
            and distinct_iv >= 3
            and (min_idf >= 30.0 or min_idf == 0.0)
        ):
            return False

    # Guard against monochrome repeated-note clichés
    if min_len >= 5 and len(set(ac[: min(min_len, 7)])) <= 1:
        same_key = infer_key_from_sig(rep.get("key_sig", "")) == infer_key_from_sig(cand.get("key_sig", ""))
        return bool(
            same_key
            and pair_al >= 0.96
            and pair_rhy >= 0.85
            and pair_len >= min(min_len, 9)
        )

    if min_len >= 7 and ac[:7] == bc[:7] and pair_al >= 0.88 and pair_rhy >= 0.65:
        return True
    if min_len in (5, 6) and ac[:min_len] == bc[:min_len] and pair_al >= 0.90 and pair_rhy >= 0.70:
        return True
    if pair_al >= 0.92 and pair_rhy >= 0.70 and pair_len >= min(min_len, 7):
        return True
    return False


def is_witness_already_noted(
    witness: dict,
    expected_aliases: Sequence[str] = (),
    query_composer: str = "",
) -> bool:
    """Return True when a RISM witness already documents the Breitkopf attribution or BrookB concordance.

    Works on BOTH Anonymus witnesses and ATTRIBUTION_CONFLICT named witnesses (e.g. Agrell -> Solnitz
    where RISM already cites 'BrookB 1966 unter Agrell').
    Distinguishes same-composer attributions (returns True -> ALREADY_NOTED_IN_RISM) from
    different-composer 700$4=cmp/att attributions (handled separately as ATTRIBUTION_CONFLICT).
    """
    brook_ref = str(witness.get("brook_ref") or "").strip()
    cat_refs = str(witness.get("cat_refs") or "").strip()
    utitle = str(witness.get("uniform_title") or "").strip()
    notes = str(witness.get("notes") or "").strip()
    cat_blob = f"{cat_refs} {utitle}".strip()

    # 1. Direct Brook / Breitkopf reference
    if brook_ref:
        return True
    if _BROOK_OR_BREITKOPF_RE.search(cat_blob) or _BROOK_OR_BREITKOPF_RE.search(notes):
        return True

    # 2. Composer-specific thematic catalogue reference in 510 or 240 uniform_title
    if cat_blob:
        m_cat = _THEMATIC_CAT_RE.search(cat_blob)
        if m_cat:
            tok = re.sub(r"[^a-z-]", "", m_cat.group(0).lower().split()[0])
            owner = _THEMATIC_CAT_OWNER.get(tok)
            if not expected_aliases:
                return True
            if owner:
                if composer_matches_rism(expected_aliases, owner, query_composer=query_composer):
                    return True
            else:
                if witness.get("is_anonymus") or composer_matches_rism(expected_aliases, cat_blob, query_composer=query_composer):
                    return True

    # 3. Structured 700$4=cmp|att added_composers naming the Breitkopf query composer
    added_cmps = parse_added_composers(witness)
    if expected_aliases and added_cmps:
        for ac_name, _ac_qual in added_cmps:
            if composer_matches_rism(expected_aliases, ac_name, query_composer=query_composer):
                return True

    # 4. Notes / cat_refs explicitly name the Breitkopf query composer
    if expected_aliases and (notes or cat_refs):
        if composer_matches_rism(expected_aliases, f"{notes} {cat_refs}", query_composer=query_composer):
            return True

    # 5. Explicit musical attribution prose in MARC 500/590
    #    - If expected_aliases is empty (Breitkopf Anonymo): any explicit musical attribution prose counts.
    #    - If expected_aliases is non-empty: only count prose if it doesn't explicitly attribute to a DIFFERENT composer
    #      (or if it mentions expected_aliases, already caught in step 4; keep generic prose on Anonymus when no named 700 contradicts).
    if notes and witness.get("is_anonymus") and not expected_aliases:
        prose_parts = [
            seg.strip()
            for seg in notes.split(" | ")
            if seg.strip() and not seg.strip().startswith("700:")
        ]
        if prose_parts:
            prose_clean = _TEXT_ONLY_ATTRIB_RE.sub("", " | ".join(prose_parts))
            if _EXPLICIT_ATTRIB_PROSE_RE.search(prose_clean):
                return True

    return False


def get_competing_700_composers(
    witness: dict,
    expected_aliases: Sequence[str] = (),
    query_composer: str = "",
) -> List[Tuple[str, str]]:
    """Return non-doubtful 700$4=cmp|att composers on an Anonymus witness that differ from the query composer."""
    out: List[Tuple[str, str]] = []
    for name, qual in parse_added_composers(witness):
        qlow = qual.lower()
        if "doubtful" in qlow or "misattributed" in qlow:
            continue
        if expected_aliases and composer_matches_rism(expected_aliases, name, query_composer=query_composer):
            continue
        out.append((name, qual))
    return out


def format_composer_consensus(witnesses: Sequence[dict]) -> Tuple[List[List], str]:
    """Summarize composer attributions across witnesses (e.g. 'Graun, J. G. ×3, Graun, C. H. ×2')."""
    counts: Counter = Counter()
    for w in witnesses:
        name = (w.get("composer") or "").strip()
        if w.get("is_anonymus") or not name:
            label = "Anonymus"
        else:
            label = name
        counts[label] += 1

    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    counts_list = [[name, cnt] for name, cnt in ordered]
    if len(witnesses) <= 1 and ordered:
        return counts_list, ordered[0][0]
    consensus = ", ".join(f"{name} ×{cnt}" for name, cnt in ordered)
    return counts_list, consensus


def cluster_witnesses(
    matches: Sequence[dict],
    expected_aliases: Optional[Sequence[str]] = None,
    is_anonymo_entry: bool = False,
    max_clusters: int = 10,
    query_composer: str = "",
) -> List[dict]:
    """Group duplicate RISM copies of the same work into Work Clusters."""
    raw_clusters: List[Dict[str, dict]] = []
    cluster_reps: List[dict] = []

    for m in matches:
        placed = False
        rid = m.get("rism_id") or f"inc:{m.get('incipit_id')}"
        for c_idx, rep in enumerate(cluster_reps):
            if _same_work_witness(rep, m):
                existing = raw_clusters[c_idx].get(rid)
                if existing is None or (m.get("score", 0.0), m.get("align_score", 0.0)) > (
                    existing.get("score", 0.0),
                    existing.get("align_score", 0.0),
                ):
                    raw_clusters[c_idx][rid] = m
                placed = True
                break
        if not placed:
            cluster_reps.append(m)
            raw_clusters.append({rid: m})

    aliases = [] if is_anonymo_entry else list(expected_aliases or [])
    q_comp = "" if is_anonymo_entry else query_composer
    clusters: List[dict] = []

    for rid_map in raw_clusters:
        witnesses = sorted(
            rid_map.values(),
            key=lambda w: (w.get("score", 0.0), w.get("align_score", 0.0), w.get("ngram_idf", 0.0)),
            reverse=True,
        )
        rep = witnesses[0]
        intra_family_conflict = False
        for w in witnesses:
            if "is_strong_candidate" not in w:
                w["is_strong_candidate"] = is_strong_candidate(w)
            if aliases:
                is_exp, mstatus = composer_matches_rism_detailed(aliases, w.get("composer", ""), query_composer=q_comp)
                w["is_expected_composer"] = is_exp
                w["composer_match_status"] = mstatus
                if mstatus == "INTRA_FAMILY_CONFLICT":
                    intra_family_conflict = True

        composer_counts, composer_consensus = format_composer_consensus(witnesses)
        named_composers = list(
            dict.fromkeys(
                (w.get("composer") or "").strip()
                for w in witnesses
                if not w.get("is_anonymus") and (w.get("composer") or "").strip()
            )
        )
        sigla = list(dict.fromkeys(w["siglum"].strip() for w in witnesses if (w.get("siglum") or "").strip()))
        brook_refs = list(dict.fromkeys(w["brook_ref"].strip() for w in witnesses if (w.get("brook_ref") or "").strip()))
        digital_urls = [
            {"rism_id": w["rism_id"], "siglum": w.get("siglum", ""), "url": w["digital_url"]}
            for w in witnesses
            if (w.get("digital_url") or "").strip()
        ]
        set_notes = [w["set_cluster_note"] for w in witnesses if w.get("set_cluster_note")]

        has_expected = bool(
            not is_anonymo_entry
            and any(bool(w.get("is_expected_composer")) for w in witnesses)
        )
        has_named = len(named_composers) > 0
        all_anon = not has_named
        any_attr = any(is_witness_already_noted(w, aliases, query_composer=q_comp) for w in witnesses)
        all_attr = all(is_witness_already_noted(w, aliases, query_composer=q_comp) for w in witnesses)
        competing_700 = []
        if all_anon:
            for w in witnesses:
                competing_700.extend(get_competing_700_composers(w, aliases, query_composer=q_comp))

        # Distinct surnames among named witnesses in this cluster (for mixed-composer flagging)
        distinct_named_surnames = set()
        for nc in named_composers:
            sn, _, _ = _extract_surname_and_given(nc)
            if sn:
                distinct_named_surnames.add(sn)
        has_mixed_composers = len(distinct_named_surnames) >= 2
        strong_flag = any(bool(w.get("is_strong_candidate", is_strong_candidate(w))) for w in witnesses)

        clusters.append(
            {
                "representative": rep,
                "witnesses": witnesses,
                "witness_count": len(witnesses),
                "score": rep.get("score", 0.0),
                "base_score": rep.get("base_score", rep.get("score", 0.0)),
                "align_score": rep.get("align_score", 0.0),
                "rhythm_sim": rep.get("rhythm_sim", 0.0),
                "ngram_idf": rep.get("ngram_idf", 0.0),
                "text_sim": max(float(w.get("text_sim", 0.0)) for w in witnesses),
                "is_strong": strong_flag,
                "composer_counts": composer_counts,
                "composer_consensus": composer_consensus,
                "named_composer_count": len(distinct_named_surnames),
                "has_mixed_composers": has_mixed_composers,
                "intra_family_conflict": intra_family_conflict,
                "competing_700_composers": competing_700,
                "sigla": sigla,
                "sigla_summary": ", ".join(sigla),
                "has_expected_composer": has_expected,
                "has_named_composer": has_named,
                "all_anonymus": all_anon,
                "any_already_attributed": any_attr,
                "all_already_attributed": all_attr,
                "brook_refs": brook_refs,
                "digital_urls": digital_urls,
                "set_cluster_note": set_notes[0] if set_notes else "",
            }
        )

    clusters.sort(key=lambda c: (c["score"], c["align_score"], c["witness_count"]), reverse=True)
    return clusters[:max_clusters]


def infer_set_id(item: dict) -> str:
    """Return explicit set_id or deterministically derive one from volume/page/composer/set."""
    meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
    src = item.get("source") if isinstance(item.get("source"), dict) else {}

    explicit = str(item.get("set_id") or meta.get("set_id") or "").strip()
    if explicit:
        return explicit

    vol = _ascii_fold(str(item.get("volume") or src.get("volume") or "vol")).replace(" ", "_")
    rec_id = str(item.get("id") or "")
    m_pg = re.match(r"^(p\d+)", rec_id)
    raw_scan = str(item.get("scan_file") or src.get("scan_file") or "").strip()
    page_tag = Path(raw_scan).stem if raw_scan else (m_pg.group(1) if m_pg else "")
    comp = re.sub(r"[^a-z0-9]+", "_", _ascii_fold(str(item.get("composer") or meta.get("composer_norm") or "anon"))).strip("_")
    label = _ascii_fold(str(item.get("work_label") or meta.get("work_type") or ""))

    genre_m = re.search(
        r"\b(sonat\w*|concert\w*|partit\w*|quartett\w*|quattr\w*|tri[oi]\w*|duett\w*|"
        r"divertiment\w*|cassat\w*|serenat\w*|ouvert\w*|sinf\w*|capricett\w*|aria|arie|scherzand\w*|sol[oi])\b",
        label,
    )
    genre = genre_m.group(1)[:6] if genre_m else "work"

    racc_m = re.search(r"\b(racc\.?\s*[ivx0-9]+|op\.?\s*[ivx0-9]+)\b", label)
    racc = re.sub(r"[^a-z0-9]+", "_", racc_m.group(1)).strip("_") if racc_m else ""

    parts = [p for p in (vol, page_tag, comp, genre, racc) if p]
    return ":".join(parts)


def extract_shelfmark_prefix(siglum: str, shelfmark: str) -> str:
    """Normalize a RISM (siglum, shelfmark) into a collection-level prefix."""
    sig = (siglum or "").strip()
    sm = (shelfmark or "").strip()
    if not sig or not sm or _NON_SHELFMARK_RE.match(sm):
        return ""

    stem = sm
    for _ in range(3):
        nxt = re.sub(
            r"(?:\s*\([^)]*\)|\s*/\s*\d+[a-z]?|\s*,\s*(?:nr\.?|no\.?|fasc\.?)?\s*\d+|\s*-\s*\d+[a-z]?)\s*$",
            "",
            stem,
            flags=re.IGNORECASE,
        ).strip()
        if nxt == stem or len(nxt) < 4:
            break
        stem = nxt

    if len(stem) < 3 or _NON_SHELFMARK_RE.match(stem):
        return ""
    return f"{sig}::{stem}"


def apply_set_cluster_boost(
    entries: List[dict],
    shelfmark_collection_sizes: Optional[Dict[str, int]] = None,
) -> dict:
    """Boost matches when >=2 works in a bounded Opus/Raccolta set match distinct RISM works under one shelfmark.

    v3 Guardrails:
    - Restricted strictly to bounded sets (2 <= set_size <= 12), NEVER anonymo catch-all groups.
    - Requires distinct RISM work IDs & leave-one-out support from another entry in the set.
    - Normalized against huge anthology shelfmarks (> 24 works in RISM -> heavily damped or skipped).
    - NEVER alters is_strong_candidate (evaluated strictly on unboosted base_score!).
    """
    by_set: Dict[str, List[dict]] = defaultdict(list)
    for entry in entries:
        sid = entry.get("set_id") or infer_set_id(entry)
        entry["set_id"] = sid
        by_set[sid].append(entry)

    detected_sets: Dict[str, dict] = {}
    sm_sizes = shelfmark_collection_sizes or {}

    for sid, group in by_set.items():
        if not (2 <= len(group) <= 12):
            continue
        # Never set-boost anonymo catch-all groups (e.g., 37 unrelated anonymous arias)
        if all(is_breitkopf_anonymo(e) for e in group):
            continue

        # Map shelfmark_prefix -> {entry_id: set(rism_ids)}
        shelf_support: Dict[str, Dict[object, Set[str]]] = defaultdict(lambda: defaultdict(set))

        for entry in group:
            eid = entry.get("id") or id(entry)
            for m in entry.get("matches", []):
                if m.get("chronologically_impossible") or m.get("has_contradictory_lyrics") or m.get("cross_genre_mismatch"):
                    continue
                al = float(m.get("align_score", 0.0))
                rhy = float(m.get("rhythm_sim", 0.0))
                if not (m.get("is_strong_candidate") or (al >= 0.84 and rhy >= 0.60)):
                    continue
                spref = extract_shelfmark_prefix(m.get("siglum", ""), m.get("shelfmark", ""))
                rid = str(m.get("rism_id") or "")
                if spref and rid:
                    shelf_support[spref][eid].add(rid)

        strong_shelves: Dict[str, int] = {}
        for spref, emap in shelf_support.items():
            if len(emap) < 2:
                continue
            # Require at least 2 distinct RISM work IDs across the set entries
            all_rids = set().union(*emap.values())
            if len(all_rids) < 2:
                continue
            # Reject huge anthology shelfmarks (e.g. GB-P O.2, massive opera binders > 24 items)
            if sm_sizes.get(spref, 0) > 24:
                continue
            strong_shelves[spref] = len(emap)

        if not strong_shelves:
            continue

        detected_sets[sid] = {
            "set_size": len(group),
            "shelfmark_clusters": strong_shelves,
            "library_composer_clusters": {},
        }

        for entry in group:
            eid = entry.get("id") or id(entry)
            changed = False
            for m in entry.get("matches", []):
                if m.get("chronologically_impossible") or m.get("has_contradictory_lyrics") or m.get("cross_genre_mismatch"):
                    continue
                al = float(m.get("align_score", 0.0))
                rhy = float(m.get("rhythm_sim", 0.0))
                spref = extract_shelfmark_prefix(m.get("siglum", ""), m.get("shelfmark", ""))
                rid = str(m.get("rism_id") or "")
                if spref not in strong_shelves or not rid or al < 0.78 or rhy < 0.50:
                    continue

                # Leave-one-out check: at least one OTHER entry in the set matches a DIFFERENT rism_id under spref
                other_rids = set()
                for oeid, rset in shelf_support[spref].items():
                    if oeid != eid:
                        other_rids.update(rset - {rid})
                if not other_rids:
                    continue

                cnt = strong_shelves[spref]
                coll_n = sm_sizes.get(spref, 0)
                anthology_damp = 0.5 if coll_n > 14 else 1.0
                boost = (0.12 if cnt >= 3 else 0.08) * anthology_damp
                note = f"Shelfmark set {spref.replace('::', ' ')} ({cnt}/{len(group)} works)"

                base_score = float(m.get("base_score", m.get("score", 0.0)))
                m["base_score"] = round(base_score, 4)
                m["set_boost"] = round(boost, 4)
                m["set_cluster_note"] = note
                m["score"] = round(base_score + boost, 4)
                # CRITICAL: do NOT flip is_strong_candidate via set_boost! Base floor remains authoritative.
                changed = True

            if changed:
                entry["matches"].sort(
                    key=lambda x: (x.get("score", 0.0), x.get("align_score", 0.0), x.get("ngram_idf", 0.0)),
                    reverse=True,
                )

    return detected_sets


def _qualifies_same_composer_concordance(cluster: dict, rank: int = 1) -> bool:
    """Accept same-composer concordances only if strong (or tightly bounded rank 1-3 near-strong)."""
    if cluster.get("is_strong"):
        return True
    if rank > 3:
        return False
    rep = cluster.get("representative") or {}
    if rep.get("chronologically_impossible") or rep.get("has_contradictory_lyrics") or rep.get("cross_genre_mismatch"):
        return False
    al = float(rep.get("align_score", 0.0))
    rhy = float(rep.get("rhythm_sim", 0.0))
    sc = float(rep.get("base_score", rep.get("score", 0.0)))
    qlen = int(rep.get("query_len", 0))
    mlen = int(rep.get("match_len", 0))
    cov = mlen / max(qlen, 1)
    text_sim = float(rep.get("text_sim", 0.0))
    if text_sim >= 0.65 and al >= 0.65 and sc >= 0.80:
        return True
    if sc >= 0.85 and cov >= STRONG_MIN_COVERAGE and al >= 0.78 and rhy >= 0.50:
        return True
    return False


def _is_ambiguous_formula(
    top: dict,
    strong_clusters: Sequence[dict],
    n_docs: int = 2_100_000,
) -> Tuple[bool, str, float]:
    """Check whether top candidate is an ambiguous Baroque/galant cliché rather than a unique concordance."""
    if len(strong_clusters) <= 1:
        rep = top.get("representative") or {}
        q_dist = int(rep.get("query_distinct_intervals", 3))
        q_rhy_dist = int(rep.get("query_distinct_rhythm", 2))
        if q_dist <= 1 and q_rhy_dist <= 1 and float(top.get("text_sim", 0.0)) < 0.65:
            return True, "Monochrome repeated-note flat-rhythm formula", 1.0
        return False, "", 1.0

    # Compare top against the best rival strong cluster
    rival = strong_clusters[1]
    margin = round(float(top.get("score", 0.0)) - float(rival.get("score", 0.0)), 4)
    rep = top.get("representative") or {}
    idf = float(rep.get("ngram_idf", top.get("ngram_idf", 0.0)))
    al = float(rep.get("align_score", top.get("align_score", 0.0)))
    rhy = float(rep.get("rhythm_sim", top.get("rhythm_sim", 0.0)))
    text_sim = float(top.get("text_sim", rep.get("text_sim", 0.0)))
    idf_scale = min(1.0, math.log(max(n_docs, 10)) / math.log(2_100_000.0))

    # Lyric-confirmed vocal hits are never generic formulas
    if text_sim >= 0.70 and al >= 0.75:
        return False, "", margin

    # High-specificity exact multi-witness hit with clear superiority isn't a formula
    if idf >= 60.0 * idf_scale and al >= 0.96 and rhy >= 0.85 and margin >= 0.04:
        return False, "", margin

    # Cliché crowd: >= 4 distinct strong work clusters without decisive separation
    if len(strong_clusters) >= 4 and margin < 0.10:
        return (
            True,
            f"Ambiguous tonal formula: {len(strong_clusters)} strong rival clusters (top margin={margin:.3f}, idf={idf:.1f})",
            margin,
        )

    # Near-tie between unrelated strong clusters
    if margin < 0.05 and idf < 55.0 * idf_scale:
        return (
            True,
            f"Near-tied unrelated strong clusters ({top['composer_consensus']} vs {rival['composer_consensus']}, margin={margin:.3f})",
            margin,
        )

    # Low absolute IDF with multiple strong hits
    if idf < 22.0 * idf_scale and len(strong_clusters) >= 2:
        return (
            True,
            f"Low-specificity motif (idf={idf:.1f}) matching {len(strong_clusters)} distinct RISM works",
            margin,
        )

    return False, "", margin


def classify_entry(
    item: dict,
    clusters: Sequence[dict],
    n_docs: int = 2_100_000,
) -> dict:
    """Classify a Breitkopf entry into one of the 7 Matcher v3 buckets + confidence tier."""
    is_anon = is_breitkopf_anonymo(item)
    meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
    q_comp = str(item.get("composer") or meta.get("composer_norm") or meta.get("composer_raw") or "").strip()
    aliases = derive_composer_aliases(item)
    strong_clusters = [c for c in clusters if c.get("is_strong")]

    def _extract_unattributed_anon_witnesses(cluster: Optional[dict]) -> List[dict]:
        if not cluster:
            return []
        out: List[dict] = []
        seen_rids: Set[str] = set()
        for w in cluster.get("witnesses") or []:
            rid = str(w.get("rism_id") or "")
            if not rid or rid in seen_rids:
                continue
            if not w.get("is_anonymus"):
                continue
            if w.get("inherited_from_parent") or w.get("already_attributed"):
                continue
            if not w.get("is_strong_candidate"):
                continue
            if is_witness_already_noted(w, aliases, query_composer=q_comp):
                continue
            if get_competing_700_composers(w, aliases, query_composer=q_comp):
                continue
            seen_rids.add(rid)
            out.append({
                "rism_id": rid,
                "siglum": w.get("siglum", ""),
                "shelfmark": w.get("shelfmark", ""),
                "score": w.get("score", 0.0),
                "base_score": w.get("base_score", w.get("score", 0.0)),
                "align_score": w.get("align_score", 0.0),
                "rhythm_sim": w.get("rhythm_sim", 0.0),
                "ngram_idf": w.get("ngram_idf", 0.0),
                "title": w.get("title", ""),
                "uniform_title": w.get("uniform_title", ""),
                "scoring": w.get("scoring", ""),
                "voice_role": w.get("voice_role", ""),
                "date": w.get("date", ""),
                "digital_url": w.get("digital_url", ""),
                "movement": w.get("movement", ""),
            })
        return out

    def _result(
        bucket: str,
        reason: str,
        winning_cluster_idx: Optional[int],
        expected_rank: Optional[int],
        top_score: float,
        tier: str,
        already_noted: bool = False,
        mixed_composers: bool = False,
        intra_family: bool = False,
    ) -> dict:
        win_c = (
            clusters[winning_cluster_idx]
            if isinstance(winning_cluster_idx, int) and 0 <= winning_cluster_idx < len(clusters)
            else None
        )
        co_anon = _extract_unattributed_anon_witnesses(win_c) if bucket == BUCKET_KNOWN_CONCORDANCE else []
        return {
            "bucket": bucket,
            "reason": reason,
            "confidence_tier": tier,
            "winning_cluster_index": winning_cluster_idx,
            "expected_cluster_rank": expected_rank,
            "top_cluster_score": top_score,
            "strong_cluster_count": len(strong_clusters),
            "already_noted_in_rism": already_noted,
            "has_mixed_composers": mixed_composers,
            "intra_family_conflict": intra_family,
            "co_clustered_anonymus_witnesses": co_anon,
        }

    if is_anon:
        top_any_score = clusters[0]["score"] if clusters else 0.0
        top_strong = [c for c in strong_clusters if (top_any_score - c["score"]) <= 0.03]
        if top_strong:
            c0 = top_strong[0]
            amb, amb_reason, margin = _is_ambiguous_formula(c0, strong_clusters, n_docs=n_docs)
            if amb:
                return _result(BUCKET_AMBIGUOUS_FORMULA, amb_reason, clusters.index(c0), None, c0["score"], TIER_C_LOW)

            for rank, c in enumerate(top_strong, start=1):
                if c.get("has_named_composer") and (rank == 1 or (top_strong[0]["score"] - c["score"]) <= 0.05):
                    w_idx = clusters.index(c)
                    tier = compute_confidence_tier(c, BUCKET_BREITKOPF_ANONYMO_IDENTIFIED, len(strong_clusters), margin, n_docs)
                    return _result(
                        BUCKET_BREITKOPF_ANONYMO_IDENTIFIED,
                        f"Breitkopf Anonymo matched named RISM work cluster: {c['composer_consensus']} ({c['sigla_summary']})",
                        w_idx,
                        None,
                        c["score"],
                        tier,
                        mixed_composers=bool(c.get("has_mixed_composers")),
                    )
            c0_witnesses = c0.get("witnesses") or []
            c0_noted = (
                any(is_witness_already_noted(w, ()) for w in c0_witnesses)
                if c0_witnesses
                else bool(c0.get("any_already_attributed"))
            )
            if c0_noted:
                w_idx = clusters.index(c0)
                tier = compute_confidence_tier(c0, BUCKET_ALREADY_NOTED_IN_RISM, len(strong_clusters), margin, n_docs)
                return _result(
                    BUCKET_ALREADY_NOTED_IN_RISM,
                    f"Breitkopf Anonymo matched RISM Anonymus with existing attribution notes ({c0['sigla_summary']})",
                    w_idx,
                    None,
                    c0["score"],
                    tier,
                    already_noted=True,
                )
        return _result(
            BUCKET_UNMATCHED,
            "Breitkopf Anonymo with no strong named RISM work cluster",
            None,
            None,
            strong_clusters[0]["score"] if strong_clusters else 0.0,
            TIER_C_LOW,
        )

    # Named Breitkopf composer: check strong (or tightly bounded rank 1-3) same-composer concordances
    for rank, c in enumerate(clusters[:10], start=1):
        has_exp = any(
            composer_matches_rism(aliases, w.get("composer", ""), query_composer=q_comp)
            for w in c.get("witnesses", [])
        )
        if has_exp and _qualifies_same_composer_concordance(c, rank=rank):
            margin = (
                round(c["score"] - strong_clusters[1]["score"], 4)
                if len(strong_clusters) >= 2 and strong_clusters[0] is c
                else 0.1
            )
            tier = compute_confidence_tier(c, BUCKET_KNOWN_CONCORDANCE, len(strong_clusters), margin, n_docs)
            mixed = bool(c.get("has_mixed_composers"))
            mix_note = " [mixed-composer cluster]" if mixed else ""
            return _result(
                BUCKET_KNOWN_CONCORDANCE,
                f"Same-composer RISM cluster at rank #{rank}: {c['composer_consensus']} ({c['witness_count']} witness{'es' if c['witness_count'] != 1 else ''}){mix_note}",
                rank - 1,
                rank,
                c["score"],
                tier,
                mixed_composers=mixed,
            )

    # Zero same-composer concordance: require top cluster (or near-tie within 0.03) to clear quality floor
    top_any_score = clusters[0]["score"] if clusters else 0.0
    eligible_strong = [c for c in strong_clusters if (top_any_score - c["score"]) <= 0.03]
    if not eligible_strong:
        return _result(
            BUCKET_UNMATCHED,
            "No top RISM work cluster cleared the strong-candidate quality floor",
            None,
            None,
            top_any_score,
            TIER_C_LOW,
        )

    top = eligible_strong[0]
    w_idx = clusters.index(top)
    amb, amb_reason, margin = _is_ambiguous_formula(top, strong_clusters, n_docs=n_docs)
    if amb:
        return _result(BUCKET_AMBIGUOUS_FORMULA, amb_reason, w_idx, None, top["score"], TIER_C_LOW)

    top_witnesses = top.get("witnesses") or []
    top_noted = (
        any(is_witness_already_noted(w, aliases, query_composer=q_comp) for w in top_witnesses)
        if top_witnesses
        else bool(top.get("any_already_attributed"))
    )

    if top.get("has_named_composer"):
        intra = bool(top.get("intra_family_conflict")) or any(
            composer_matches_rism_detailed(aliases, w.get("composer", ""), query_composer=q_comp)[1] == "INTRA_FAMILY_CONFLICT"
            for w in top_witnesses
        )
        tier = compute_confidence_tier(top, BUCKET_ATTRIBUTION_CONFLICT, len(strong_clusters), margin, n_docs)
        intra_note = " [intra-family given-name conflict]" if intra else ""
        noted_note = " [already noted in RISM]" if top_noted else ""
        return _result(
            BUCKET_ATTRIBUTION_CONFLICT,
            f"Zero same-composer match; top strong cluster attributed to {top['composer_consensus']} ({top['sigla_summary']}){intra_note}{noted_note}",
            w_idx,
            None,
            top["score"],
            tier,
            already_noted=top_noted,
            mixed_composers=bool(top.get("has_mixed_composers")),
            intra_family=intra,
        )

    # Top strong cluster is Anonymus:
    # 1. Check if already noted in RISM for the query composer / BrookB / thematic catalogue
    if top_noted:
        tier = compute_confidence_tier(top, BUCKET_ALREADY_NOTED_IN_RISM, len(strong_clusters), margin, n_docs)
        return _result(
            BUCKET_ALREADY_NOTED_IN_RISM,
            f"Strong RISM Anonymus cluster already carries BrookB/same-composer attribution notes ({top['sigla_summary']})",
            w_idx,
            None,
            top["score"],
            tier,
            already_noted=True,
        )

    # 2. Check if RISM 700$4=cmp|att attributes this Anonymus record to a DIFFERENT composer
    competing_700 = top.get("competing_700_composers") or []
    if not competing_700 and top_witnesses:
        for w in top_witnesses:
            competing_700.extend(get_competing_700_composers(w, aliases, query_composer=q_comp))
    if competing_700:
        c700_names = ", ".join(dict.fromkeys(f"{nm} ({ql})" if ql else nm for nm, ql in competing_700[:3]))
        tier = compute_confidence_tier(top, BUCKET_ATTRIBUTION_CONFLICT, len(strong_clusters), margin, n_docs)
        return _result(
            BUCKET_ATTRIBUTION_CONFLICT,
            f"RISM Anonymus carries 700$4=cmp/att attribution to different composer: {c700_names} ({top['sigla_summary']})",
            w_idx,
            None,
            top["score"],
            tier,
            already_noted=True,
        )

    tier = compute_confidence_tier(top, BUCKET_ANONYMUS_CONCORDANCE_CANDIDATE, len(strong_clusters), margin, n_docs)
    return _result(
        BUCKET_ANONYMUS_CONCORDANCE_CANDIDATE,
        f"Zero same-composer incipit match; strong unattributed RISM Anonymus cluster ({top['witness_count']} witness{'es' if top['witness_count'] != 1 else ''}: {top['sigla_summary']})",
        w_idx,
        None,
        top["score"],
        tier,
    )


_GENRE_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "sinfonia": ("sinf", "symph", "ouvert"),
    "sonata": ("sonat", "sonatin"),
    "duetto": ("duet", "duos", "duo ", "deux ", "2 fl", "2 vl", "a 2"),
    "trio": ("trio", "terzett", "trois ", "a 3"),
    "quartetto": ("quart", "quattr", "a 4"),
    "quintetto": ("quint", "a 5"),
    "concerto": ("concert",),
    "partita": ("partit", "parth", "divert", "cassat", "serenat"),
    "solo": ("solo", "soli", "sonat"),
    "aria": ("aria", "arie", "cantat", "opera", "motett", "messa", "mass"),
    "capriccio": ("capric", "fantas", "fuga", "ricerc"),
}

_OPUS_RE = re.compile(r"\b(?:op(?:us|era|\.)?)\s*\.?\s*(prima|seconda|terza|quarta|quinta|sesta|[ivxlc]+|\d+)\b", re.IGNORECASE)
_ROMAN_TO_INT = {
    "prima": 1, "seconda": 2, "terza": 3, "quarta": 4, "quinta": 5, "sesta": 6,
    "i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8,
    "ix": 9, "x": 10, "xi": 11, "xii": 12, "xiii": 13, "xiv": 14, "xv": 15,
}
_CITY_EQUIV = {
    "amsterd": "amsterdam", "amsterdam": "amsterdam",
    "parigi": "paris", "paris": "paris",
    "londra": "london", "london": "london",
    "lipsia": "leipzig", "leipzig": "leipzig",
    "nurnberg": "nurnberg", "norimberga": "nurnberg",
    "berlino": "berlin", "berlin": "berlin",
    "vienna": "wien", "wien": "wien",
}


def _extract_opus_num(text: str) -> Optional[int]:
    m = _OPUS_RE.search(text or "")
    if not m:
        return None
    tok = m.group(1).lower()
    if tok.isdigit():
        return int(tok)
    return _ROMAN_TO_INT.get(tok)


def _extract_genres(text: str) -> Set[str]:
    low = _ascii_fold(text or "")
    out: Set[str] = set()
    for g, kws in _GENRE_KEYWORDS.items():
        if any(kw in low for kw in kws):
            out.add(g)
    return out


class RISMMatcher:
    """Fast local Breitkopf -> RISM search engine (Matcher v3)."""

    def __init__(
        self,
        db_path: Path = RISM_DIR / "rism.sqlite",
        index_dir: Path = RISM_DIR / "inv_index",
    ):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self.meta = json.loads((index_dir / "meta.json").read_text(encoding="utf-8"))
        self.n_docs = self.meta["n_indexed_incipits"]
        self.c_off = np.load(index_dir / "chrom_offsets.npy", mmap_mode="r")
        self.c_pos = np.load(index_dir / "chrom_postings.npy", mmap_mode="r")
        self.d_off = np.load(index_dir / "diat_offsets.npy", mmap_mode="r")
        self.d_pos = np.load(index_dir / "diat_postings.npy", mmap_mode="r")
        self._text_index: Optional[Dict[str, List[Tuple[int, str]]]] = None
        self._unincipited_by_surname: Optional[Dict[str, List[tuple]]] = None
        self._shelfmark_counts: Optional[Dict[str, int]] = None

        cols = {row[1] for row in self.conn.execute("PRAGMA table_info(sources)").fetchall()}
        self._has_v3_cols = {"record_type", "date_min", "date_max", "composer_birth", "added_composers"}.issubset(cols)
        self._has_digital_urls_json = "digital_urls_json" in cols

    def close(self) -> None:
        self.conn.close()

    def _ensure_text_index(self) -> Dict[str, List[Tuple[int, str]]]:
        """Lazily load normalized RISM 031$t text incipits into an inverted word/bigram/phonetic lookup."""
        if self._text_index is not None:
            return self._text_index
        idx: Dict[str, List[Tuple[int, str]]] = defaultdict(list)
        for inc_id, raw_txt in self.conn.execute(
            "SELECT id, text_incipit FROM incipits WHERE text_incipit IS NOT NULL AND text_incipit != ''"
        ):
            nt = normalize_vocal_text(raw_txt)
            if not nt:
                continue
            words = nt.split()
            if not words:
                continue
            item = (int(inc_id), nt)
            keys: Set[str] = set()
            keys.add("w0:" + words[0])
            if len(words[0]) >= 3:
                keys.add("p0:" + _phonetic_word_key(words[0]))
            if len(words) >= 2:
                keys.add("bi:" + words[0] + "_" + words[1])
            # Index first two content words (len >= 4, not stopword)
            c_added = 0
            for w in words[:4]:
                if len(w) >= 4 and w not in _TEXT_STOPWORDS:
                    keys.add("cw:" + w)
                    c_added += 1
                    if c_added >= 2:
                        break
            for k in keys:
                idx[k].append(item)
        self._text_index = idx
        return idx

    def _search_text_candidates(self, q_text: str, max_hits: int = 250) -> Dict[int, float]:
        qn = normalize_vocal_text(q_text)
        if len(qn) < 4:
            return {}
        words = qn.split()
        if not words:
            return {}
        text_idx = self._ensure_text_index()

        # Gather candidates across exact first word, phonetic first word, opening bigram, and content words
        cand_map: Dict[int, str] = {}
        lookup_keys: List[str] = ["w0:" + words[0]]
        if len(words[0]) >= 3:
            lookup_keys.append("p0:" + _phonetic_word_key(words[0]))
        if len(words) >= 2:
            lookup_keys.append("bi:" + words[0] + "_" + words[1])
        for w in words[:4]:
            if len(w) >= 4 and w not in _TEXT_STOPWORDS:
                lookup_keys.append("cw:" + w)

        for lk in lookup_keys:
            bucket = text_idx.get(lk)
            if not bucket:
                continue
            # Guard against huge single-word buckets when bigram/first-word already exists
            if lk.startswith("cw:") and len(bucket) > 8000 and cand_map:
                continue
            for inc_id, norm_t in bucket:
                if inc_id not in cand_map:
                    cand_map[inc_id] = norm_t

        if not cand_map:
            return {}

        hits: List[Tuple[float, int]] = []
        for inc_id, norm_t in cand_map.items():
            sim = text_incipit_similarity(qn, norm_t)
            if sim >= 0.65:
                hits.append((sim, inc_id))
        hits.sort(reverse=True)
        return {inc_id: sim for sim, inc_id in hits[:max_hits]}

    def get_shelfmark_prefix_counts(self, prefixes: Sequence[str]) -> Dict[str, int]:
        """Count how many RISM sources share each (siglum, shelfmark_prefix) to damp huge anthologies."""
        if not prefixes:
            return {}
        if self._shelfmark_counts is None:
            self._shelfmark_counts = {}
        out: Dict[str, int] = {}
        missing = [p for p in set(prefixes) if p and p not in self._shelfmark_counts]
        for spref in missing:
            if "::" not in spref:
                self._shelfmark_counts[spref] = 0
                continue
            sig, stem = spref.split("::", 1)
            row = self.conn.execute(
                "SELECT COUNT(*) FROM sources WHERE siglum = ? AND shelfmark >= ? AND shelfmark < ?",
                (sig, stem, stem + "\uffff"),
            ).fetchone()
            self._shelfmark_counts[spref] = int(row[0]) if row else 0
        for p in prefixes:
            if p:
                out[p] = self._shelfmark_counts.get(p, 0)
        return out

    def _ensure_unincipited_index(self) -> Dict[str, List[tuple]]:
        """Lazily load all named RISM sources with ZERO incipits, indexed by normalized surname."""
        if self._unincipited_by_surname is not None:
            return self._unincipited_by_surname

        idx: Dict[str, List[tuple]] = defaultdict(list)
        if self._has_v3_cols:
            sql = """
                SELECT s.rism_id, s.record_type, s.composer_name, s.composer_birth, s.composer_death,
                       s.title, s.uniform_title, s.date_raw, s.date_min, s.date_max, s.scoring, s.siglum
                FROM sources s
                WHERE s.is_anonymus = 0
                  AND s.composer_name != ''
                  AND NOT EXISTS (SELECT 1 FROM incipits i WHERE i.rism_id = s.rism_id)
            """
        else:
            sql = """
                SELECT s.rism_id, 'unknown', s.composer_name, NULL, NULL,
                       s.title, s.uniform_title, s.date_raw, NULL, NULL, s.scoring, s.siglum
                FROM sources s
                WHERE s.is_anonymus = 0
                  AND s.composer_name != ''
                  AND NOT EXISTS (SELECT 1 FROM incipits i WHERE i.rism_id = s.rism_id)
            """

        for row in self.conn.execute(sql):
            cname = row[2] or ""
            sn, _, _ = _extract_surname_and_given(cname)
            if not sn:
                continue
            rec = (
                row[0],  # rism_id
                row[1] or "unknown",  # record_type
                cname,   # composer_name
                row[3],  # composer_birth
                row[4],  # composer_death
                row[5] or "",  # title
                row[6] or "",  # uniform_title
                row[7] or "",  # date_raw
                row[8],  # date_min
                row[9],  # date_max
                row[10] or "",  # scoring
                row[11] or "",  # siglum
            )
            idx[sn].append(rec)
            # Also index ASCII-folded raw surname if different from umlaut-expanded sn
            sn_raw = _ascii_fold(cname.split(",", 1)[0]).strip()
            sn_parts = [t for t in re.findall(r"[a-z]+", sn_raw) if t not in _NOBLE_PARTICLES]
            if sn_parts and sn_parts[-1] != sn:
                idx[sn_parts[-1]].append(rec)

        self._unincipited_by_surname = idx
        return idx

    def check_unincipited_survival(self, item: dict) -> dict:
        """Query RISM sources with ZERO incipits for same-composer prints/MSS matching genre/opus/scoring."""
        if is_breitkopf_anonymo(item):
            return {
                "survival_status": SURVIVAL_NO_NAMED_RISM,
                "unincipited_match_count": 0,
                "unincipited_rism_matches": [],
            }

        meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
        q_comp = str(item.get("composer") or meta.get("composer_norm") or meta.get("composer_raw") or "").strip()
        aliases = derive_composer_aliases(item)
        if not aliases:
            return {
                "survival_status": SURVIVAL_NO_NAMED_RISM,
                "unincipited_match_count": 0,
                "unincipited_rism_matches": [],
            }

        bk_year = extract_breitkopf_year(item)
        work_text = f"{item.get('work_label') or ''} {item.get('instrumentation') or ''} {item.get('notes') or ''}"
        q_genres = _extract_genres(work_text)
        q_opus = _extract_opus_num(work_text)
        q_family = _classify_scoring_family(work_text, text_incipit=item.get("text_incipit") or "")
        q_low = _ascii_fold(work_text)
        q_cities = {canon for kw, canon in _CITY_EQUIV.items() if kw in q_low}

        uninc_idx = self._ensure_unincipited_index()
        seen_rids: Set[str] = set()
        candidates: List[Tuple[float, dict]] = []

        for alias in aliases:
            for rec in uninc_idx.get(alias, ()):
                rid = rec[0]
                if rid in seen_rids:
                    continue
                seen_rids.add(rid)
                (
                    _, rtype, cname, cbirth, cdeath, title, utitle,
                    date_raw, dmin, dmax, scoring, siglum,
                ) = rec
                if not composer_matches_rism(aliases, cname, query_composer=q_comp):
                    continue
                ok_date, _ = check_chronological_plausibility(bk_year, cbirth, cdeath, dmin, dmax)
                if not ok_date:
                    continue

                full_txt = f"{title} {utitle} {scoring}"
                r_genres = _extract_genres(full_txt)
                r_opus = _extract_opus_num(full_txt)
                r_family = _classify_scoring_family(scoring, "", f"{title} {utitle}")
                r_low = _ascii_fold(full_txt)

                score = 0.0
                reasons: List[str] = []
                if rtype == "print":
                    score += 3.0
                    reasons.append("RISM A/I print")
                elif rtype == "manuscript":
                    score += 1.0
                    reasons.append("un-incipited MS")
                else:
                    score += 0.5

                genre_overlap = q_genres & r_genres
                if genre_overlap:
                    score += 3.5
                    reasons.append("genre:" + ",".join(sorted(genre_overlap)[:2]))
                elif q_genres and r_genres and _is_cross_genre_vocal_mismatch(q_family, r_family):
                    continue

                if q_opus is not None and r_opus is not None and q_opus == r_opus:
                    score += 4.5
                    reasons.append(f"op.{q_opus}")

                if q_family != "unknown" and r_family == q_family:
                    score += 2.0
                    reasons.append(f"scoring:{q_family}")

                if q_cities and any(c in r_low for c in q_cities):
                    score += 1.5
                    reasons.append("city")

                # Require at least genre/opus/scoring agreement OR print under exact composer
                if not (genre_overlap or (q_opus is not None and r_opus == q_opus) or (q_family != "unknown" and r_family == q_family) or rtype == "print"):
                    continue

                candidates.append(
                    (
                        score,
                        {
                            "rism_id": rid,
                            "record_type": rtype,
                            "composer": cname,
                            "title": (title or utitle)[:160],
                            "date": date_raw,
                            "scoring": scoring[:100],
                            "siglum": siglum,
                            "match_reasons": reasons,
                        },
                    )
                )

        if not candidates:
            return {
                "survival_status": SURVIVAL_NO_NAMED_RISM,
                "unincipited_match_count": 0,
                "unincipited_rism_matches": [],
            }

        candidates.sort(key=lambda t: (t[0], t[1]["record_type"] == "print"), reverse=True)
        has_print = any(c[1]["record_type"] == "print" for c in candidates)
        status = SURVIVAL_UNINCIPITED_PRINT if has_print else SURVIVAL_UNINCIPITED_MS
        return {
            "survival_status": status,
            "unincipited_match_count": len(candidates),
            "unincipited_rism_matches": [c[1] for c in candidates[:5]],
        }

    def _compute_real_idf(self, q_chrom: Sequence[int], q_diat: Sequence[int], t_chrom: Sequence[int], t_diat: Sequence[int]) -> float:
        """Compute true corpus IDF for shared 4-grams/5-grams (used for SQLite prefix hits)."""
        q_c = set(encode_chrom_4grams(q_chrom)) & set(encode_chrom_4grams(t_chrom))
        q_d = set(encode_diat_5grams(q_diat)) & set(encode_diat_5grams(t_diat))
        total = 0.0
        for g in q_c:
            df = int(self.c_off[g + 1]) - int(self.c_off[g])
            if df > 0:
                total += math.log((self.n_docs + 1.0) / (df + 1.0))
        for g in q_d:
            df = int(self.d_off[g + 1]) - int(self.d_off[g])
            if df > 0:
                total += 0.65 * math.log((self.n_docs + 1.0) / (df + 1.0))
        return total

    def search_pae(
        self,
        pae: str,
        clef: str = "G-2",
        key_sig: str = "",
        time_sig: str = "",
        instrumentation: str = "",
        top_k: int = 15,
        candidate_pool: int = 450,
        max_df_frac: float = 0.04,
        text_incipit: str = "",
        strong_only: bool = False,
        breitkopf_year: int = 1780,
        work_label: str = "",
        era_min: Optional[int] = None,
        era_max: Optional[int] = None,
        query_composer_birth: Optional[int] = None,
        query_composer_death: Optional[int] = None,
        anonymus_backfill: int = 15,
    ) -> List[dict]:
        """Blindly search ALL 2.15M RISM incipits for a PAEC (+ optional vocal text) query."""
        parsed = parse_pae(pae, clef=clef, key_sig=key_sig, time_sig=time_sig)
        feats = parsed.to_features()
        q_chrom = feats["chromatic_intervals"]
        q_diat = feats["diatonic_intervals"]
        q_raw_chrom, q_raw_diat, q_raw_dur = parsed.raw_interval_vectors()
        q_dur = feats["duration_ratios"]
        q_midis = feats["midi_pitches"]
        q_text_norm = normalize_vocal_text(text_incipit)

        text_cand_sims: Dict[int, float] = {}
        if q_text_norm:
            text_cand_sims = self._search_text_candidates(q_text_norm, max_hits=250)

        short_vocal_mode = len(q_chrom) < 4
        # Allow 3-interval (4-note) exact prefix fallback even without lyrics, or short vocal mode
        if short_vocal_mode and not text_cand_sims and len(q_chrom) < 3:
            return []

        q_family = _classify_scoring_family(instrumentation, title=work_label, text_incipit=text_incipit)
        if q_text_norm and q_family == "unknown":
            q_family = "vocal"

        scores: Dict[int, float] = {}
        top_ids: List[int] = []
        seen_ids: Set[int] = set()
        prefix_only_ids: Set[int] = set()

        if len(q_chrom) >= 4:
            if len(q_chrom) <= 6:
                candidate_pool = max(candidate_pool, 1800)
                max_df_frac = max(max_df_frac, 0.08)
            elif len(q_chrom) <= 8:
                candidate_pool = max(candidate_pool, 900)

            max_df = max(int(self.n_docs * max_df_frac), 25)

            c_grams_set = set(encode_chrom_4grams(q_chrom))
            if q_raw_chrom and q_raw_chrom != q_chrom:
                c_grams_set.update(encode_chrom_4grams(q_raw_chrom))
            c_grams = list(c_grams_set)
            d_grams = list(set(encode_diat_5grams(q_diat)))

            surviving = sum(
                1 for g in c_grams if 0 < (int(self.c_off[g + 1]) - int(self.c_off[g])) <= max_df
            )
            if surviving < 2:
                max_df = max(int(self.n_docs * 0.25), 50)
                candidate_pool = max(candidate_pool, 2000)

            for g in c_grams:
                s, e = int(self.c_off[g]), int(self.c_off[g + 1])
                df = e - s
                if df == 0 or df > max_df:
                    continue
                idf = math.log((self.n_docs + 1.0) / (df + 1.0))
                for doc_id in self.c_pos[s:e]:
                    did = int(doc_id)
                    scores[did] = scores.get(did, 0.0) + idf

            for g in d_grams:
                s, e = int(self.d_off[g]), int(self.d_off[g + 1])
                df = e - s
                if df == 0 or df > max_df:
                    continue
                idf = 0.65 * math.log((self.n_docs + 1.0) / (df + 1.0))
                for doc_id in self.d_pos[s:e]:
                    did = int(doc_id)
                    scores[did] = scores.get(did, 0.0) + idf

            top_ids = sorted(scores.keys(), key=lambda k: scores[k], reverse=True)[:candidate_pool] if scores else []
            seen_ids = set(top_ids)

            # Fixed SQLite prefix fallback: trailing comma prevents '-2' matching '-20',
            # and NO hardcoded fake 15.0 IDF!
            prefix_queries = []
            if len(q_chrom) >= 4:
                p4 = ",".join(str(x) for x in q_chrom[:4])
                prefix_queries.append((key_sig or "", p4, 200))
            if len(q_chrom) >= 7:
                p7 = ",".join(str(x) for x in q_chrom[:7])
                prefix_queries.append((key_sig or "", p7, 200))
            for ks_q, pref, lim in prefix_queries:
                try:
                    for sql_q, params in (
                        ("SELECT id FROM incipits WHERE key_sig=? AND chrom_iv = ? LIMIT ?", (ks_q, pref, lim)),
                        ("SELECT id FROM incipits WHERE key_sig=? AND chrom_iv >= ? AND chrom_iv < ? LIMIT ?", (ks_q, pref + ",", pref + ",\uffff", lim)),
                    ):
                        for (pid,) in self.conn.execute(sql_q, params):
                            if pid not in seen_ids:
                                top_ids.append(pid)
                                seen_ids.add(pid)
                                prefix_only_ids.add(pid)
                except sqlite3.OperationalError:
                    pass
        elif len(q_chrom) == 3 and not text_cand_sims:
            # 3-interval fallback for 4-note instrumental incipits
            p3 = ",".join(str(x) for x in q_chrom)
            try:
                for sql_q, params in (
                    ("SELECT id FROM incipits WHERE key_sig=? AND chrom_iv = ? LIMIT 150", (key_sig or "", p3)),
                    ("SELECT id FROM incipits WHERE key_sig=? AND chrom_iv >= ? AND chrom_iv < ? LIMIT 150", (key_sig or "", p3 + ",", p3 + ",\uffff")),
                ):
                    for (pid,) in self.conn.execute(sql_q, params):
                        if pid not in seen_ids:
                            top_ids.append(pid)
                            seen_ids.add(pid)
                            prefix_only_ids.add(pid)
            except sqlite3.OperationalError:
                pass

        for tid in text_cand_sims:
            if tid not in seen_ids:
                top_ids.append(tid)
                seen_ids.add(tid)
                scores.setdefault(tid, 0.0)

        if not top_ids:
            return []

        # Fetch full metadata + vectors from SQLite in chunks (SQLite max bind params = 999)
        if self._has_v3_cols:
            extra_cols = (
                "s.composer_qualifier, s.composer_dates, s.composer_birth, s.composer_death, "
                "s.record_type, s.date_min, s.date_max, s.parent_rism_id, s.added_composers, "
                + ("s.digital_urls_json" if self._has_digital_urls_json else "'' AS digital_urls_json")
            )
        else:
            extra_cols = (
                "s.composer_qualifier, '' AS composer_dates, NULL AS composer_birth, NULL AS composer_death, "
                "'unknown' AS record_type, NULL AS date_min, NULL AS date_max, s.parent_rism_id, "
                "'' AS added_composers, '' AS digital_urls_json"
            )

        rows = []
        for i0 in range(0, len(top_ids), 800):
            chunk = top_ids[i0 : i0 + 800]
            placeholders = ",".join("?" for _ in chunk)
            rows.extend(
                self.conn.execute(
                    f"""
                    SELECT
                        i.id AS incipit_id, i.rism_id, i.work_no, i.movement_no, i.excerpt_no,
                        i.voice_role, i.text_incipit, i.clef, i.key_sig, i.time_sig, i.key_label, i.pae_raw,
                        i.note_count, i.midi_pitches, i.chrom_iv, i.diat_iv, i.raw_chrom_iv, i.dur_ratios,
                        s.composer_name, s.composer_auth_id, s.is_anonymus, s.title,
                        s.uniform_title, s.scoring, s.date_raw, s.siglum, s.shelfmark,
                        s.brook_ref, s.already_attributed, s.cat_refs, s.notes_summary, s.digital_url,
                        {extra_cols}
                    FROM incipits i
                    JOIN sources s ON s.rism_id = i.rism_id
                    WHERE i.id IN ({placeholders})
                    """,
                    chunk,
                ).fetchall()
            )

        # Batch-resolve RISM 773 parent records so child records inherit parent composer/title/dates/notes
        parent_ids = list({r["parent_rism_id"] for r in rows if r["parent_rism_id"]})
        parents_by_id: Dict[str, sqlite3.Row] = {}
        if parent_ids:
            p_cols = (
                "rism_id, composer_name, composer_auth_id, composer_qualifier, is_anonymus, title, "
                "uniform_title, date_raw, brook_ref, cat_refs, notes_summary"
                + (
                    ", composer_dates, composer_birth, composer_death, record_type, date_min, date_max, added_composers"
                    if self._has_v3_cols
                    else ", '' AS composer_dates, NULL AS composer_birth, NULL AS composer_death, 'unknown' AS record_type, NULL AS date_min, NULL AS date_max, '' AS added_composers"
                )
            )
            for i0 in range(0, len(parent_ids), 800):
                pchunk = parent_ids[i0 : i0 + 800]
                ph = ",".join("?" for _ in pchunk)
                for prow in self.conn.execute(
                    f"SELECT {p_cols} FROM sources WHERE rism_id IN ({ph})",
                    pchunk,
                ):
                    parents_by_id[prow["rism_id"]] = prow

        ranked: List[dict] = []
        q_clef_norm = (clef or "").strip().upper()
        q_distinct_iv = len(set(q_chrom))
        q_distinct_rhy = len(set(round(x, 1) for x in q_dur))
        q_entropy = _interval_entropy(q_chrom)
        idf_scale = min(1.0, math.log(max(self.n_docs, 10)) / math.log(2_100_000.0))

        for row in rows:
            t_chrom = _parse_int_csv(row["chrom_iv"])
            t_diat = _parse_int_csv(row["diat_iv"])
            t_raw_chrom = _parse_int_csv(row["raw_chrom_iv"]) if row["raw_chrom_iv"] else t_chrom
            t_dur = _parse_float_csv(row["dur_ratios"])
            t_midis = _parse_int_csv(row["midi_pitches"])
            r_text = row["text_incipit"] or ""

            # Inherit 773 parent metadata when present
            parent = parents_by_id.get(row["parent_rism_id"]) if row["parent_rism_id"] else None
            eff_composer = row["composer_name"] or ""
            eff_is_anon = bool(row["is_anonymus"])
            eff_qual = row["composer_qualifier"] or ""
            eff_comp_dates = row["composer_dates"] or ""
            eff_comp_birth = row["composer_birth"]
            eff_comp_death = row["composer_death"]
            eff_date_min = row["date_min"]
            eff_date_max = row["date_max"]
            eff_notes = row["notes_summary"] or ""
            eff_brook = row["brook_ref"] or ""
            eff_added_cmp = row["added_composers"] or ""
            parent_title = ""
            inherited_from_parent = ""

            if parent is not None:
                parent_title = parent["title"] or parent["uniform_title"] or ""
                if eff_is_anon and not bool(parent["is_anonymus"]) and (parent["composer_name"] or "").strip():
                    eff_composer = parent["composer_name"]
                    eff_is_anon = False
                    eff_qual = parent["composer_qualifier"] or eff_qual
                    eff_comp_dates = parent["composer_dates"] or eff_comp_dates
                    eff_comp_birth = parent["composer_birth"] if parent["composer_birth"] is not None else eff_comp_birth
                    eff_comp_death = parent["composer_death"] if parent["composer_death"] is not None else eff_comp_death
                    inherited_from_parent = parent["rism_id"]
                if eff_date_min is None and parent["date_min"] is not None:
                    eff_date_min = parent["date_min"]
                if eff_date_max is None and parent["date_max"] is not None:
                    eff_date_max = parent["date_max"]
                if not eff_brook and parent["brook_ref"]:
                    eff_brook = parent["brook_ref"]
                if parent["notes_summary"]:
                    eff_notes = (eff_notes + " | [773 Parent] " + parent["notes_summary"]) if eff_notes else ("[773 Parent] " + parent["notes_summary"])
                if parent["added_composers"]:
                    eff_added_cmp = (eff_added_cmp + "; " + parent["added_composers"]) if eff_added_cmp else parent["added_composers"]

            t_sim = text_cand_sims.get(row["incipit_id"], 0.0)
            if q_text_norm and r_text and t_sim == 0.0:
                t_sim = text_incipit_similarity(q_text_norm, r_text)

            # Contradictory vocal lyrics check
            has_contradictory_lyrics = bool(
                q_text_norm and len(q_text_norm) >= 4
                and r_text and len(normalize_vocal_text(r_text)) >= 4
                and t_sim < 0.20
            )

            # Raise target truncation cap to 120 when vocal lyrics match (catches post-ritornello entries!)
            max_t_len = 120 if t_sim >= 0.65 else 40
            align_norm, rhythm_sim, match_len, start_off = _local_align_intervals(
                q_chrom, t_chrom, q_diat, t_diat, q_dur, t_dur, max_target_len=max_t_len
            )

            # Grace-inclusive fallback alignment when either side has grace notes
            if (q_raw_chrom != q_chrom or t_raw_chrom != t_chrom) and align_norm < 0.94 and len(q_raw_chrom) >= 4:
                if t_raw_chrom != t_chrom and row["pae_raw"]:
                    t_parsed_raw = parse_pae(
                        row["pae_raw"],
                        clef=row["clef"] or "G-2",
                        key_sig=row["key_sig"] or "",
                        time_sig=row["time_sig"] or "",
                    )
                    t_rc, t_rd, t_rr = t_parsed_raw.raw_interval_vectors()
                else:
                    t_rc, t_rd, t_rr = t_chrom, t_diat, t_dur
                if t_rc:
                    al2, rhy2, ml2, off2 = _local_align_intervals(
                        q_raw_chrom, t_rc, q_raw_diat, t_rd, q_raw_dur, t_rr, max_target_len=max_t_len
                    )
                    if al2 > align_norm + 0.05:
                        align_norm, rhythm_sim, match_len, start_off = al2, max(rhythm_sim, rhy2), ml2, off2

            # Compute true IDF for SQLite prefix-only candidates
            raw_idf = scores.get(row["incipit_id"], 0.0)
            if row["incipit_id"] in prefix_only_ids and raw_idf == 0.0:
                raw_idf = self._compute_real_idf(q_chrom, q_diat, t_chrom, t_diat)

            k_bonus = _keysig_bonus(key_sig, row["key_sig"])
            m_bonus = _meter_bonus(time_sig, row["time_sig"])
            t_title_full = f"{row['title'] or ''} | {row['uniform_title'] or ''}".strip(" |")
            t_family = _classify_scoring_family(row["scoring"], row["voice_role"], t_title_full, r_text)
            cross_genre = _is_cross_genre_vocal_mismatch(q_family, t_family)
            s_bonus = _scoring_bonus(q_family, row["scoring"], row["voice_role"], t_title_full, r_text)
            v_pen = _voice_role_penalty(clef, instrumentation, row["voice_role"], row["clef"])

            chrono_ok, chrono_reason = check_chronological_plausibility(
                breitkopf_year=breitkopf_year,
                composer_birth=eff_comp_birth,
                composer_death=eff_comp_death,
                date_min=eff_date_min,
                date_max=eff_date_max,
                brook_ref=eff_brook,
                era_min=era_min,
                era_max=era_max,
                query_composer_birth=query_composer_birth,
                query_composer_death=query_composer_death,
            )
            chrono_pen = 0.0 if chrono_ok else -0.50
            lyric_pen = -0.45 if has_contradictory_lyrics else 0.0

            if short_vocal_mode and text_cand_sims:
                clef_bonus = 0.05 if q_clef_norm and q_clef_norm == (row["clef"] or "").strip().upper() else 0.0
                pitch_bonus = 0.05 if (q_midis and t_midis and q_midis[0] == t_midis[0]) else 0.0
                pos_bonus = 0.04 if start_off == 0 else 0.0
                if len(q_chrom) == 0:
                    composite = 0.72 * t_sim + clef_bonus + pitch_bonus + k_bonus + m_bonus + s_bonus + chrono_pen + lyric_pen
                else:
                    composite = (
                        0.40 * t_sim
                        + 0.35 * align_norm
                        + 0.10 * rhythm_sim
                        + clef_bonus
                        + pitch_bonus
                        + pos_bonus
                        + k_bonus
                        + m_bonus
                        + s_bonus
                        + chrono_pen
                        + lyric_pen
                    )
            else:
                # Corpus-calibrated absolute IDF specificity (saturates smoothly at high real IDF;
                # generic 7-IDF Baroque clichés get ~0.20 instead of 1.00!)
                idf_denom = max(35.0 * idf_scale, 3.0)
                abs_idf_norm = 1.0 - math.exp(-raw_idf / idf_denom) if raw_idf > 0 else 0.0
                pos_bonus = 0.05 if start_off <= 1 else (0.01 if start_off <= 3 else -0.06)
                # Query-relative coverage (eliminates short-target denominator inflation!)
                q_cov = match_len / max(len(q_chrom), 1)
                text_bonus = (0.18 * t_sim) if (t_sim >= 0.65 and align_norm >= 0.65) else 0.0
                # Low-entropy flat-rhythm repeated-note penalty
                entropy_pen = -0.18 if (q_distinct_iv <= 1 and q_distinct_rhy <= 1) else (
                    -0.06 if (q_entropy < 1.1 and len(q_chrom) <= 6) else 0.0
                )

                composite = (
                    0.50 * align_norm
                    + 0.08 * rhythm_sim
                    + 0.18 * abs_idf_norm
                    + 0.16 * min(q_cov, 1.0)
                    + pos_bonus
                    + k_bonus
                    + m_bonus
                    + s_bonus
                    + v_pen
                    + text_bonus
                    + entropy_pen
                    + chrono_pen
                    + lyric_pen
                )

            item_dict = {
                "score": round(composite, 4),
                "base_score": round(composite, 4),
                "align_score": round(align_norm, 3),
                "ngram_idf": round(raw_idf, 2),
                "rhythm_sim": round(rhythm_sim, 3),
                "text_sim": round(t_sim, 3),
                "match_len": match_len,
                "query_len": len(q_chrom),
                "query_coverage": round(match_len / max(len(q_chrom), 1), 3) if q_chrom else 0.0,
                "query_distinct_intervals": q_distinct_iv,
                "query_distinct_rhythm": q_distinct_rhy,
                "start_offset": start_off,
                "same_key": k_bonus > 0.0,
                "set_boost": 0.0,
                "set_cluster_note": "",
                "rism_id": row["rism_id"],
                "incipit_id": row["incipit_id"],
                "movement": f"{row['work_no']}.{row['movement_no']}.{row['excerpt_no']}",
                "composer": eff_composer,
                "composer_auth_id": row["composer_auth_id"] or "",
                "composer_qualifier": eff_qual,
                "composer_dates": eff_comp_dates,
                "composer_birth": eff_comp_birth,
                "composer_death": eff_comp_death,
                "is_anonymus": eff_is_anon,
                "record_type": row["record_type"] or "unknown",
                "already_attributed": bool(row["already_attributed"]),
                "added_composers": eff_added_cmp,
                "parent_rism_id": row["parent_rism_id"] or "",
                "parent_title": parent_title,
                "inherited_from_parent": inherited_from_parent,
                "title": row["title"],
                "uniform_title": row["uniform_title"],
                "scoring": row["scoring"],
                "voice_role": row["voice_role"],
                "text_incipit": r_text,
                "siglum": row["siglum"],
                "shelfmark": row["shelfmark"],
                "date": row["date_raw"],
                "date_min": eff_date_min,
                "date_max": eff_date_max,
                "chronologically_impossible": not chrono_ok,
                "chrono_reason": chrono_reason,
                "has_contradictory_lyrics": has_contradictory_lyrics,
                "cross_genre_mismatch": cross_genre,
                "clef": row["clef"],
                "key_sig": row["key_sig"],
                "time_sig": row["time_sig"],
                "pae_raw": row["pae_raw"],
                "chrom_iv": t_chrom,
                "diat_iv": t_diat,
                "dur_ratios": t_dur,
                "brook_ref": eff_brook,
                "cat_refs": row["cat_refs"],
                "notes": eff_notes,
                "digital_url": row["digital_url"],
                "digital_urls_json": row["digital_urls_json"] or "",
            }
            item_dict["is_strong_candidate"] = is_strong_candidate(item_dict, n_docs=self.n_docs)
            ranked.append(item_dict)

        ranked.sort(key=lambda x: (x["score"], x["align_score"], x["ngram_idf"]), reverse=True)
        if strong_only:
            ranked = [r for r in ranked if r["is_strong_candidate"]]
        out = ranked[:top_k]
        if anonymus_backfill > 0 and len(ranked) > top_k:
            extra_anon = [
                r for r in ranked[top_k:]
                if r.get("is_anonymus") and r.get("is_strong_candidate")
            ][:anonymus_backfill]
            if extra_anon:
                out = out + extra_anon
        return out

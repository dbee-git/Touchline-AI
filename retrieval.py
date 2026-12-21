"""Context-aware football retrieval with optional MiniLM and FAISS."""

import re
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from pathlib import Path
from functools import lru_cache
import os
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

HOME = Path(os.getenv("TOUCHLINE_ENCODER", Path(__file__).with_name("encoder")))
enabled = all(
    (HOME / n).is_file() for n in ["tokenizer.json", "model_quint8_avx2.onnx"]
)


@lru_cache(maxsize=1)
def load():
    from tokenizers import Tokenizer
    import onnxruntime as ort

    tok = Tokenizer.from_file(str(HOME / "tokenizer.json"))
    tok.enable_truncation(max_length=256)
    tok.enable_padding()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    return tok, ort.InferenceSession(
        str(HOME / "model_quint8_avx2.onnx"),
        sess_options=opts,
        providers=["CPUExecutionProvider"],
    )


def embed(texts):
    tok, session = load()
    vectors = []
    for start in range(0, len(texts), 32):
        enc = tok.encode_batch(texts[start : start + 32])
        feed = {
            k: np.array([getattr(t, v) for t in enc], dtype=np.int64)
            for k, v in zip(
                ("input_ids", "token_type_ids", "attention_mask"),
                ("ids", "type_ids", "attention_mask"),
            )
        }
        h = session.run(None, {i.name: feed[i.name] for i in session.get_inputs()})[0]
        mask = feed["attention_mask"][..., None].astype("float32")
        v = (h * mask).sum(1) / mask.sum(1).clip(1)
        vectors.append(v / np.linalg.norm(v, axis=1, keepdims=True).clip(1e-9))
    return np.ascontiguousarray(np.vstack(vectors), dtype="float32")


patterns = r"""penalt(?:y|ies)|spot[ -]kicks?
goalkeepers?|keepers?|goalies?
set[ -]pieces?|dead[ -]ball|corners?|free[ -]kicks?
middle|centr(?:al|e)|center
aerial|headers?|in the air
red card|saw red|sent off|dismissed|second booking|two cautions
substitut(?:e|ion)s?|off the bench
dribbl(?:e|es|ing)|take[ -]ons?|went past
counter[ -]?press(?:ing)?|pressed immediately|gegenpressing
possession|keep the ball|kept the ball|ball retention
miss(?:ed|es)?|wasted|squandered
offside|beyond the defence
switch(?:ed)? play|point of attack|diagonal balls?
overlap(?:ping)?|outside the winger
clean sheets?|shutouts?|kept [a-z ]{0,35} scoreless|without conceding
blocked|blocks?|charged down|closed down
intercept(?:ed|ions?)?|cut out|read the pass
clear(?:ed|ances?)?|hooked away|removed the danger
through balls?|defence[ -]splitting|slipped [a-z ]{0,35} through
assist(?:s|ed)?|set up|provided the final pass
equalis(?:ed|er)|equaliz(?:ed|er)|drew level|levelled
comeback|came from behind|overturned [a-z ]{0,35} deficit
low block|sat deep|dropped back|defend(?:ed)? the lead
woodwork|crossbar|upright|hit the post
cut[ -]?back|pulled [a-z ]{0,35} back|squared [a-z ]{0,35} back
booking|booked|yellow card|cautioned
press(?:ing|ed)?|closed down|applied pressure
counter[ -]?attack|fast break|on the break""".splitlines()

CONCEPTS = tuple(re.compile(r"\b(?:" + p + r")\b", re.I) for p in patterns)
DAYS = set("monday tuesday wednesday thursday friday saturday sunday".split())


def terms(text):
    return set(re.findall(r"\b\w{2,}\b", text.lower())) - ENGLISH_STOP_WORDS


def build_document_index(documents):
    import faiss

    vectors = embed(list(documents))
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    return index


@lru_cache(maxsize=8)
def cached_document_index(documents):
    return build_document_index(documents)


def document_index(documents):
    # Keys include every normalized passage in order. Only opt in on trusted data.
    if (os.getenv("TOUCHLINE_CACHE_DOCUMENTS") == "1"
            and len(documents) <= 256 and sum(map(len, documents)) <= 200000):
        return cached_document_index(tuple(documents))
    return build_document_index(documents)


clear_document_cache = cached_document_index.cache_clear
document_cache_info = cached_document_index.cache_info


DAY_ALIASES = {d[:3]: d for d in DAYS}


def normalize_time(text):
    return re.sub(r"\b(?:mon|tue|wed|thu|fri|sat|sun)\b", lambda m:
                  DAY_ALIASES[m[0].lower()], text, flags=re.I)


def initial_search(query, docs, k=3, dense=True, expand=True):
    """Return (passage index, lexical similarity, semantic similarity) tuples."""
    query = normalize_time(query)
    docs = [normalize_time(d) for d in docs]
    query_terms = terms(query)
    if not docs or not query_terms or k <= 0:
        return []
    rows = list(map(terms, docs))
    # Explicit dates constrain the candidate set before rank fusion.
    dates = (query_terms & DAYS) | {t for t in query_terms if re.fullmatch(r"(19|20)\d{2}", t)}
    allowed = np.array([dates <= row for row in rows])
    if len(query_terms & DAYS) > 1:
        allowed = np.array([bool(row & dates & DAYS) and dates - DAYS <= row for row in rows])
    if not allowed.any():
        return []
    names = {w.lower() for d in docs for w in re.findall(r"\b[A-Z][\w-]+\b", d)}
    context = {w for w in query_terms & names
               if 2 <= sum(w in row for row in rows) < len(rows)}
    context.update(dates)
    if not query_terms - context:
        context.clear()

    def strip_context(text):
        return re.sub(r"\b\w+\b", lambda m: "" if m[0].lower() in context else m[0], text)

    texts = [strip_context(t) for t in [query, *docs]]
    # Concept tokens are repeated so a shared football concept outweighs
    # incidental word overlap in the lexical ranking. Weight chosen on the
    # development split (Hit@3 81/90 -> 88/90); held-out Hit@3 was unchanged
    # and Hit@1 rose, so the change was retained.
    augmented = [
        t + " " + " ".join(f"concept{i} concept{i} concept{i}"
                           for i, p in enumerate(CONCEPTS + (EVENTS if expand else ()))
                           if p.search(t))
        for t in texts
    ]
    try:
        matrix = TfidfVectorizer(
            ngram_range=(1, 2), stop_words="english",
            strip_accents="unicode", max_features=60000,
        ).fit_transform(augmented)
        lexical = cosine_similarity(matrix[:1], matrix[1:])[0]
    except ValueError as error:
        if "empty vocabulary" not in str(error):
            raise
        lexical = np.zeros(len(docs))

    boost = np.ones(len(docs))
    if context:
        boost += [len(context & row) / len(context) for row in rows]

    semantic = np.zeros(len(docs))
    rankings = [(lexical * boost, 1.0)]
    if enabled and dense:
        index = document_index(tuple(texts[1:]))
        similarities, ids = index.search(embed([texts[0]]), len(docs))
        semantic[ids[0]] = similarities[0]
        hybrid = lexical + 1.25 * np.maximum(semantic - 0.27, 0)


    # Keep the semantic ranking independent so lexical overlap cannot
    # crowd all paraphrases out of the shortlist.
    if enabled and dense:
        rankings = [(lexical * boost, .4), (hybrid * boost, .35),
                    (np.maximum(semantic - .27, 0) * boost, .25)]
    fused = np.zeros(len(docs))
    for values, weight in rankings:
        values = np.where(allowed, values, 0)
        for rank, idx in enumerate(np.argsort(-values, kind="stable")[:max(3, k)], 1):
            if values[idx] <= 0:
                break
            fused[idx] += weight / (1 + rank)

    return [
        (int(i), round(float(lexical[i]), 3), round(float(semantic[i]), 3))
        for i in np.argsort(-fused, kind="stable")[:k] if fused[i] > 0
    ]

# Expand event terms separately from the API's sentence-level evidence rules.
EVENTS = tuple(re.compile(r"\b(?:" + p + r")\b", re.I) for p in (
    r"shootout|penalt(?:y|ies)|spot[ -]kicks?|penalty mark",
    r"line.breaking|vertical pass(?:es)?|break lines|central channel|through the middle",
    r"possession|ball retention|recycl(?:e|ed|ing) play|slow the tempo|keep the ball",
    r"overlap(?:ping)?|provide[ds]? width|stretch play|outside the winger",
    r"turnovers?|counter[ -]?press|losing possession|loss of possession",
    r"deep block|low block|drop(?:ped)? back|retreat(?:ed)?|protect [a-z ]{0,25}lead|defend [a-z ]{0,25}advantage|preserve [a-z ]{0,25}score",
    r"sitters?|point blank|close range|few yards|clear chances?",
    r"off the bench|change of personnel|substitutions?|substitutes?|add a forward",
    r"offside|high line|step(?:ped)? up together",
    r"switch(?:ed)? play|far flank|opposite wing|diagonal balls?|point of attack",
    r"wide|flanks?|wings?|byline|width",
    r"finish(?:ing|er)?|netted|goals?|scor(?:e|ed|ing)",
    r"dismissal|sending off|red card|two cautions|second booking|dismissed",
    r"saves?|saved|stopped|denied|prevented",
))
FACTS = tuple(re.compile(r"\b(?:" + p + r")\b", re.I) for p in (
    r"attendance|spectators?|crowd size", r"referees?|officiated",
    r"salar(?:y|ies)|wages?|paycheck", r"stadium|venue|ground",
    r"percentage|percent|per cent|possession rate", r"xg|expected goals", r"transfer fee|transfer cost|fee",
    # Fact-type guards: a question asking for one of these facts may only
    # return passages that mention that fact type. This abstains instead of
    # returning a topically similar passage that cannot answer the question.
    r"titles?|troph(?:y|ies)|champions?|championship|league winners?",
    r"sold|sign(?:ed|ing)?|transfers?|bought|purchased",
    r"contracts?|expires?|expiry|release clause",
    r"captains?|captained|armband", r"formation|lineup|line-up|starting (?:xi|eleven)",
    r"bonus(?:es)?",
))


def retrieve(query, docs, k=3, dense=True):
    """Prefer event evidence after enforcing explicit time and fact constraints."""
    if not docs or k < 1:
        return []
    query = normalize_time(query)
    required = [p for p in FACTS if p.search(query)]
    eligible = [i for i,d in enumerate(docs) if all(p.search(d) or ("percentage" in p.pattern and "%" in d) for p in required)]
    if not eligible:
        return []
    events = [p for p in EVENTS if p.search(query)]
    if not events:
        return [(eligible[i], lex, sem) for i, lex, sem in initial_search(
            query, [docs[i] for i in eligible], k, dense, expand=False)]
    def expand(text):
        return sum(bool(pattern.search(text)) for pattern in events)

    shortlist = initial_search(query, [docs[i] for i in eligible], max(k, 12), dense)
    scored = []
    for rank, (idx, lex, sem) in enumerate(shortlist):
        i = eligible[idx]
        support = expand(docs[i]) / max(1, len(events))
        score = 1/(rank+2) + .55*support + .25*sem
        scored.append((score, (i, lex, sem)))
    scored.sort(key=lambda item: -item[0])
    return [hit for _, hit in scored[:k]]

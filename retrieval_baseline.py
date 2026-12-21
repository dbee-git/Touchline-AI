"""CPU MiniLM and exact FAISS search with lexical rank fusion."""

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


def retrieve(query, docs, k=3, dense=True):
    if not docs:
        return []
    try:
        X = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            strip_accents="unicode",
            max_features=60000,
        ).fit_transform([query] + docs)
        lex = cosine_similarity(X[:1], X[1:])[0]
    except ValueError:
        lex = np.zeros(len(docs))
    sem = np.zeros(len(docs))
    use = enabled and dense
    if use:
        import faiss

        v = embed([query] + docs)
        index = faiss.IndexFlatIP(v.shape[1])
        index.add(v[1:])
        scores, ids = index.search(v[:1], len(docs))
        sem[ids[0]] = scores[0]
    fused = np.zeros(len(docs))
    for weights, cut, weight in [(lex, 0.0, 1), (sem, 0.27, 1.25)]:
        for rank, i in enumerate(np.argsort(-weights)):
            if weights[i] <= cut:
                break
            fused[i] += weight / (10 + rank)
    return [
        (int(i), round(float(lex[i]), 3), round(float(sem[i]), 3))
        for i in np.argsort(-fused)[:k]
        if fused[i] > 0
    ]

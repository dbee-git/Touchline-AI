from downloads import download
from pathlib import Path

root = Path(__file__).with_name("encoder")
root.mkdir(exist_ok=True)


for f, sha in [
    (
        "tokenizer.json",
        "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    ),
    (
        "onnx/model_quint8_avx2.onnx",
        "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
    ),
]:
    target = root / Path(f).name
    download("https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/" + f, target, sha)

# Touchline AI

**Who contributes more when two players get equal minutes?** Touchline lets you compare football statistics, challenge claims and search scouting reports. Each comparison shows the numbers behind it. The optional local language model can request a supporting statistic and draft an answer from retrieved passages.

![Comparing two players with their underlying rates](ask.png)

## Run the demo

The public demo generates 16 fictional players. It runs without an API key. The historical research snapshot, fitted forecast trees, provider branding and downloaded models are excluded. Use a clean checkout with Python 3.11 or 3.12.

On macOS run `bash Start.command` for basic mode or `bash AI.command` for local inference. The AI launcher needs curl and a compatible llama-cpp-python wheel. First setup downloads roughly 491 MiB of model assets. Rerun the command after a network interruption to resume where supported. Files must pass SHA-256 verification.

On Linux or macOS you can also start basic mode manually.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python demo.py
python -m uvicorn server:app --host 127.0.0.1 --port 8765
```

Open [Touchline](http://127.0.0.1:8765). Check [backend status](http://127.0.0.1:8765/api/status) for the model and semantic search flags. Stop the server with Ctrl+C.

1. Open **Ask** and enter “Compare the attacking ratings of Leo Vale and Mika Reed.” Follow with “What if they played equal minutes?”
2. In **Verify**, try “Leo Vale scored 18 goals.” Change the number and compare the verdicts.
3. In **Reports**, paste “The visiting goalkeeper saved two penalties in the shootout.” In AI mode ask “How many spot kicks did the keeper stop?” Check the cited passage.

![Demo league rankings and scoring profile](league.png)

## How an answer is built

```mermaid
flowchart LR
  Q[Question] --> I[Name resolution and intent classification]
  I --> B[Browser calculations]
  I --> A[FastAPI analyst]
  A --> S[SQLite metrics]
  A --> L[Optional Qwen metric selection]
  L --> S
  S --> V[Check values]
  B --> V
  V --> E[Evidence table]
```

The classifier uses character TF-IDF features and a linear SVM. Explicit rules handle common phrases and unsupported questions. SQL expressions come from a fixed list. The browser checks each returned value. The attack score weights non-penalty goals per 90 at 60% and assists per 90 at 40%, using within-edition percentiles. The league cutoff is 900 minutes. This measure ignores position and defensive contribution.

## Report retrieval and generation

```mermaid
flowchart LR
  D[PDF or text] --> P[Overlapping passages]
  P --> T[TF-IDF]
  P --> M[MiniLM embeddings]
  M --> F[FAISS cosine search]
  F --> R[Reciprocal rank fusion]
  T --> R
  R --> G[Qwen 2.5 draft]
  G --> C[Citation and number checks]
  C --> U[Draft or passages only]
```

The local backend supports text PDFs. Use trusted reports. The citation check can miss misattribution and incorrect reasoning. Review the source before using a generated claim. Basic mode uses lexical retrieval.

## Evaluation

| Diagnostic | Result | Scope |
|---|---:|---|
| Intent classification | 25/28 correct, macro F1 0.890 | Seven classes before routing rules |
| TF-IDF retrieval | Hit@3 12/24, MRR@3 0.500 | 12 synthetic passages |
| Hybrid retrieval | Hit@3 21/24, MRR@3 0.806 | Same 12 keyword and 12 paraphrase queries |

These small, developer-authored tests measure component behavior. They do not estimate accuracy for arbitrary football questions. Inspect [intent predictions](intent-results.json) and [retrieval rankings](retrieval-results.json). The historical forecast and regression tests require separate [research inputs](RESEARCH.md).

### Reproduce checks

From the activated environment after building the demo, run

```bash
python -m pip install playwright httpx
python -m playwright install chromium
python -m unittest test_downloads
python smoke.py
python test_intents.py
```

After full AI setup, run `python test_search.py` and `TOUCHLINE_GGUF="$PWD/touchline.gguf" python test_ai.py`. CI runs the basic checks without downloading weights.

### Code map

| Area | Files |
|---|---|
| UI and language routing | template.html, ui.js, analyst.js, studio.js, engine.js |
| Data and scoring | intelligence.py, analytics.sql, train.py |
| API and model tools | server.py, assistant.py, retrieval.py |
| Demo and packaging | demo.py, pack.py, downloads.py |

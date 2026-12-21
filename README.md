# Touchline AI

[Open the interactive demo](https://dbee-git.github.io/Touchline-AI/) · [Validation runs](https://github.com/dbee-git/Touchline-AI/actions/workflows/demo-release.yml)

Explore a fictional league of 16 players in your browser. Start with Leo Vale and choose **Compare attacking output**. Open **Reports → Load example**, select **MiniLM** or **MiniLM + Qwen**, then search. PDF processing requires the local setup.

**Who contributes more when two players get equal minutes?** Touchline lets you compare football statistics, challenge claims and search scouting reports. Each comparison shows the numbers behind it. The optional local language model can request a supporting statistic and select a source sentence for review.

![Comparing two players with their underlying rates](ask.png)

## Try report search

Click **Try AI report search → Load example → Search**. “Who netted?” finds the sentence containing “scored”. Change the question to “What was the attendance?” to see an unsupported query. Pasted reports stay in the browser on GitHub Pages.

The build trains logistic regression on 36 hand-written phrases across nine football topics. The browser combines the exported weights with word overlap. Partial matches are labelled and should be treated as leads. The local API uses its own retrieval pipeline and excludes partial matches from model selection.

### Optional browser inference

Quick search works offline once the page loads. Enhanced modes fetch Transformers.js 3.7.2, MiniLM q8 and optionally Qwen2.5 0.5B q4 on demand. Qwen generates a source ID, and the app displays the original sentence. Partial matches can be irrelevant. Large downloads, browser memory limits or network restrictions can trigger a labelled fallback. Use only non-sensitive notes with this public demo.

### Match report checks

Run `python report_eval.py` after building the demo with Node 18+, httpx and the Python dependencies installed. The script exercises the bundled JavaScript and FastAPI separately. It also checks invalid source IDs and fabricated model text with a mock.

| Check | Browser | Local lexical |
|---|---:|---:|
| Correct first page on authored questions | 5/6 | 5/6 |
| Unsupported questions returning no results | 6/6 | 6/6 |
| Published quiz questions retrieving the right page, including partial matches | 3/3 | 3/3 |

These checks use short UEFA excerpts with added competition labels from [Madrid–Dortmund](https://www.uefa.com/uefachampionsleague/news/028e-1b07e18d875a-ba78e4b9d9fc-1000--highlights-report-madrid-win-champions-league/), [Spain–England](https://www.uefa.com/uefaeuro/history/news/028f-1b5e5c2b7b67-d5faab9be20b-1000--euro-2024-final-spain-2-1-england-late-oyarzabal-winner-earns-la-roja-reco/) and [City–Inter](https://www.uefa.com/uefachampionsleague/news/0282-1839b24603ef-36e94e63621d-1000--highlights-report-man-city-win-champions-league/). External questions come from [TriviaGong](https://triviagong.com/pdf/manchester-city-fc-trivia.pdf#page=3) and [Hajma](https://hajma.app/en/questions/euro).

We adjusted the matching rules after seeing these examples. Initially the browser found 0/3 external pages and local search found 1/3. Both still miss “Who hit the winner for Spain?” Use these as regression checks only. A larger blind evaluation on full reports is still needed. These results measure passage retrieval, not answer accuracy.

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
  F --> H[Hybrid ranking]
  T --> H
  H --> R[Weighted rank fusion]
  T --> R
  R --> G[Sentence evidence filter]
  G --> C[Optional Qwen source selection]
  C --> U[Original text with page references]
```

The local backend supports text PDFs. Use trusted reports. The model can select a source ID or abstain. The server supplies the text. Check the original context because even an exact excerpt may be irrelevant. Basic mode uses lexical retrieval.

## Selected Python retriever

The default Python search uses date constraints, missing-fact checks, concept-weighted lexical ranking and event reranking. Shared football concepts are weighted three times in the TF-IDF text so a concept match outweighs incidental word overlap. Questions asking for a fact type a passage never mentions (attendance, salary, captain, formation, contract, transfer, trophy, bonus and similar) return no passage instead of a topically similar one. It considers up to 12 candidates for a top-three request. Queries without a recognised event use the date-aware ranker. Browser inference uses a separate implementation.

[Matched benchmark](https://github.com/dbee-git/Touchline-AI/actions/runs/50859763588) with MiniLM on the same questions

| Ranker | Development Hit@3 | Reserved Hit@1 | Reserved Hit@3 | Weekday Hit@3 (reserved) | Unsupported hits (both splits) |
|---|---:|---:|---:|---:|---:|
| Previous fusion | 73/90 | 24/60 | 33/60 | 7/20 | 6/10 |
| Date-aware | 71/90 | 26/60 | 41/60 | 10/20 | 6/10 |
| Event reranker (previous selected) | 81/90 | 28/60 | 43/60 | 12/20 | 2/10 |
| **Concept-weighted + fact guards** | **88/90** | **31/60** | **43/60** | **11/20** | **0/10** |

The concept weight was chosen on the development split only (Hit@3 81/90 to 88/90, Hit@1 75/90 to 82/90); on the reserved split Hit@3 was unchanged at 43/60, Hit@1 rose from 28/60 to 31/60, weekday Hit@3 slipped from 12/20 to 11/20, and unsupported questions returning passages fell from 2/10 to 0/10 across both splits. Lexical-only ranking also improved (reserved Hit@3 26/60 to 28/60). Weekday top-one performance remains weak at 2/20 on reserved questions. Vocabulary was informed by development prompts, and reserved performance was used in selection between a small number of candidates. These are regression results, not a generalisation estimate. The table measures raw retrieval before sentence checks or Qwen selection.

Run `python benchmark_compare.py` for this matched comparison on identical splits (add `--lexical-only` without the encoder, `--latency` to time cached retrieval). It exits non-zero if the selected ranker regresses against the frozen references, and runs in CI: lexical-only in the demo checks, hybrid in the validation job.

`python fresh_eval.py` runs a post-freeze diagnostic: 12 event topics, clubs and questions that do not appear in the benchmark and were not used for tuning (48 supported questions plus 6 unsupported). Hybrid Hit@3 was 30/48 before two fact-guard bugs it exposed were fixed (a `captained` guard that never matched, and an `officials` guard that blocked legitimate VAR questions), and 32/48 after, with 0/6 unsupported returning passages; lexical-only was 14/48. It is authored by the same developer, so it is a generalisation smoke test, not a blind benchmark.

Run `python validate_retrieval.py` after encoder setup. The comparison uses frozen previous fusion in `previous_fusion.py`, the date-aware reference in `trial.py` and the selected implementation in `retrieval.py`. Cached retrieval latency measured about 20 ms mean on a shared-CPU VM for both the previous and current ranker (no regression); earlier GitHub Actions runs measured about 6.6 ms. Latency depends on hardware and excludes generation.

## Earlier scouting report experiments

A query about a keeper stopping a spot kick can now match a passage about a goalkeeper saving a penalty. The retriever adds shared football concepts to TF-IDF, boosts matches for names and weekdays, then combines the lexical and hybrid rankings with weighted reciprocal rank fusion (60% and 40%). The API returns the underlying similarities for inspection.

### Development benchmark

Each of 25 events has two competing reports. The development split contains 90 questions across 15 events, plus six questions without supporting evidence. All 50 passages are searchable. The remaining ten topics are reserved for evaluation.

| Method | Hit@1 | Hit@3 | MRR@3 | Unsupported queries with hits |
|---|---:|---:|---:|---:|
| Original hybrid | 35.56% | 53.33% | 0.4296 | 6/6 |
| Context-aware lexical | 60.00% | 75.56% | 0.6704 | 1/6 |
| Weighted fusion | 62.22% | 81.11% | 0.7056 | 3/6 |

These local Apple Silicon measurements cover synthetic development questions. The weights were selected on this split. Fusion retrieved the target among the first three passages for 73 of 90 questions. Time-specific queries remain challenging (19/30 at rank three or better). Returning a passage does not establish that it answers the question.

Run from the repository root with the encoder installed. Choose fresh output filenames on each run.

```bash
python -m unittest test_retrieval
python touchline_benchmark.py --baseline --split dev --out original-dev.json
python touchline_benchmark.py --split dev --out fusion-dev.json
```

Use `--lexical-only` without encoder assets. Set `TOUCHLINE_CACHE_DOCUMENTS=1` only for trusted local workloads. The optional cache retains up to eight ordered passage collections and FAISS indexes in memory. Changed text, order or query-dependent normalization can cause a miss. Leave caching off for sensitive uploads. Restart the process or call `retrieval.clear_document_cache()` to clear entries.

## Original component diagnostics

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

## Local Docker demo

Build the fictional league and run the basic FastAPI service on loopback.

```bash
docker build -t touchline-demo .
docker run --rm -p 127.0.0.1:8765:8765 touchline-demo
```

Open http://127.0.0.1:8765. The image excludes downloaded models and historical data. Keep the API local because it accepts user reports.

## Held-out retrieval check

In the earlier two-ranking version, on 60 synthetic questions for ten reserved topics, lexical Hit@3 fell from 24/60 to 22/60. Unsupported questions returning passages fell from 4/4 to 2/4. The football vocabulary helped on development questions but did not transfer consistently. These questions share the same document collection and templates with development.

On those same questions, hybrid Hit@3 improved by one passage, from 32/60 to 33/60. Hit@1 rose from 22/60 to 24/60. Time-specific Hit@3 rose from 4/20 to 7/20, while paraphrase Hit@3 fell from 8/20 to 6/20. Three of four unsupported questions still returned passages. Check the source before relying on an answer.

In a [GitHub Actions run](https://github.com/dbee-git/Touchline-AI/actions/runs/50773490921), caching reduced mean retrieval time from 56.33 ms to 6.61 ms over 90 sequential questions on the same 50 reports. The cache recorded 86 hits and four misses. All passage IDs and scores matched. These timings exclude language generation and depend on repeated content.

With the semantic dependencies and verified encoder installed, run `python validate_retrieval.py` to compare baseline and fusion on the reserved questions. The script also times 90 sequential development queries with a loaded model and an initially empty cache, then checks that caching preserves every returned score and passage ID.



### Date-aware retrieval and live evaluation

[First revised run](https://github.com/dbee-git/Touchline-AI/actions/runs/50857073457) on the same 60 synthetic questions yielded 41/60 hybrid Hit@3, including 10/20 weekday and 11/20 paraphrase queries. Weekday Hit@1 remained 0/20. The raw retriever still returned candidates for 3/4 unsupported queries. This split has now been examined repeatedly. It is a regression benchmark.

The Python retriever now filters explicit weekdays and years before merging lexical, hybrid and semantic rankings. It treats the dates as passage-level constraints. It cannot resolve relative dates or reliably separate events within a multi-day passage. The previous scores above remain historical. See the latest [validation job](https://github.com/dbee-git/Touchline-AI/actions/workflows/demo-release.yml) for the revised results.

Run `python full_reports.py` to request five UEFA match pages, with English Wikipedia match articles as fallback, and rank overlapping windows from their paragraphs. The audit uses three winner questions adapted from [Football365](https://www.football365.com/news/football-quiz-champions-league-final-winning-scorer) and the three published prompts above. Competition labels are provided. Coverage varies with source availability. An answer mention in the correct report can still describe the wrong event. Treat this as a small retrieval diagnostic. No articles are saved.

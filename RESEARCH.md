## Reproducibility and sources

Personal, non-commercial research snapshot prepared 14 December 2026. No live updates. 19 editions, 5,613 fixtures. No raw feeds or model weights are included. Review provider terms before publishing or distributing.

- https://github.com/hudl/open-data supplies StatsBomb research data and branding for 495 matches in World Cup 2022, Euro 2024 and La Liga 2015/16. Detailed derived metrics include xG, shot assists, shots, passes and estimated minutes. See LICENSE.pdf. Added time is excluded from estimated minutes. Providers can disagree on assists.
- https://github.com/dcaribou/transfermarkt-datasets supplies club data frozen 6 July 2026. The 14 recent league editions use game and player IDs, goals, minutes and provider assists. Own goals and shootouts are excluded. Appearances may be incomplete even if match scores agree. Historical training records are aggregated over covered leagues. A player moving between leagues may have different model inputs from their displayed edition.
- https://github.com/martj42/international_results supplies 2018 and 2026 World Cup scorer-only summaries. Names and teams can collide. Neither tournament supports assists here.

The research data is excluded. Use a separate working directory for this build. For source refresh, install pandas, numpy and scikit-learn 1.8.0. Use games.gz, appearances.gz and game_events.gz (renamed compressed CSV files), results.csv and goalscorers.csv in INPUT_FOLDER. Make a second filename events.gz for game_events.gz. Run python build.py INPUT_FOLDER then python train.py INPUT_FOLDER. On Unix with curl, python fetch.py and python advanced.py rebuild StatsBomb summaries using /tmp. Run python intelligence.py then python pack.py again. Source revisions can change totals. The tree exporter relies on the scikit-learn 1.8 internals.

## Tests

    python -m pip install playwright httpx
    python -m playwright install chromium
    python test.py
    python evaluate.py
    TOUCHLINE_GGUF="$PWD/touchline.gguf" python live_test.py

The 133 deterministic regression checks in evaluation.json use seven generated cases for each edition. They are not a language accuracy or independent factual benchmark. The browser tests separately exercise spelling, navigation, suggested questions, mobile layout, tree parity and local PDF retrieval. The model probes require real inference.

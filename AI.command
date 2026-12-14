#!/bin/bash
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install --only-binary=llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu llama-cpp-python==0.3.38
.venv/bin/python -m pip install -r semantic-requirements.txt
.venv/bin/python setup_encoder.py
.venv/bin/python setup_model.py
export TOUCHLINE_GGUF="$PWD/touchline.gguf"
if [ ! -f Touchline.html ]; then .venv/bin/python demo.py; fi
(
  for i in {1..90}; do
    if curl -fsS --max-time 2 http://127.0.0.1:8765/api/status >/dev/null 2>&1; then
      open http://127.0.0.1:8765
      exit
    fi
    sleep 1
  done
) &
exec .venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port 8765

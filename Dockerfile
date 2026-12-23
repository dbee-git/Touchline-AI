FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY demo.py intelligence.py pack.py analytics.sql intents.json template.html engine.js studio.js analyst.js ui.js tour.js ./
RUN python demo.py
COPY server.py assistant.py retrieval.py ./
USER 10001:10001
RUN python -c "from server import app"
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/status', timeout=4)"
CMD ["python","-m","uvicorn","server:app","--host","0.0.0.0","--port","8765"]

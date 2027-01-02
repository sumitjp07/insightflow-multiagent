FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: -r requirements.txt \
    && useradd --create-home --uid 10001 app
COPY agents agents
COPY workflow workflow
COPY tools tools
COPY memory/*.py memory/schema.sql memory/
COPY static static
COPY sample_data sample_data
COPY server.py config.py verify_setup.py ./
RUN chown app:app memory
USER app
EXPOSE 8000
HEALTHCHECK --interval=20s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/',timeout=3)"
CMD ["python","-m","uvicorn","server:app","--host","0.0.0.0","--port","8000","--no-access-log"]

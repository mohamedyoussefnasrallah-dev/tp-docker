FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1

# /data doit appartenir à appuser : un volume nommé vide reprend
# les droits du dossier de l'image au premier montage
RUN useradd --no-create-home appuser \
    && mkdir /data \
    && chown appuser /data

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

USER appuser

EXPOSE 5000

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:5000/sante')"]

CMD ["python", "app.py"]

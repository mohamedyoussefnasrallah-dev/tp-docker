FROM python:3.13-slim

# Affiche les logs immédiatement dans "docker logs"
ENV PYTHONUNBUFFERED=1

# Utilisateur sans privilèges, activé plus bas avec USER
RUN useradd --no-create-home appuser

WORKDIR /app

# Les dépendances d'abord : cette couche reste en cache
# tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Le code ensuite, car il change souvent
COPY app.py .

# L'application ne tourne pas en root
USER appuser

# Documente le port ; la publication se fait avec "docker run -p"
EXPOSE 5000

CMD ["python", "app.py"]

"""monapp : un compteur gardé dans un volume et un journal des visites en base."""
import fcntl
import os
import socket
from pathlib import Path

import psycopg
from flask import Flask

app = Flask(__name__)

FICHIER_COMPTEUR = Path(os.environ.get("FICHIER_COMPTEUR", "/data/compteur.txt"))


def mot_de_passe():
    """Lit le mot de passe dans un secret Swarm s'il existe, sinon dans l'environnement."""
    fichier = os.environ.get("DB_PASSWORD_FILE")
    if fichier:
        return Path(fichier).read_text().strip()
    return os.environ.get("DB_PASSWORD", "")


def incrementer_compteur():
    """Ajoute 1 au compteur. Le verrou évite de perdre des visites simultanées."""
    with open(FICHIER_COMPTEUR, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        valeur = int(f.read() or 0) + 1
        f.seek(0)
        f.truncate()
        f.write(str(valeur))
    return valeur


def enregistrer_visite():
    """Ajoute la visite en base et renvoie (total, cinq dernières visites)."""
    with psycopg.connect(
        host=os.environ.get("DB_HOST", "db"),  # nom du service, résolu par le DNS de Docker
        dbname=os.environ.get("DB_NAME", "monapp"),
        user=os.environ.get("DB_USER", "monapp"),
        password=mot_de_passe(),
        connect_timeout=3,
    ) as conn:
        # Verrou : deux réplicas ne créent pas la table en même temps
        conn.execute("SELECT pg_advisory_xact_lock(1)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS visites ("
            "id SERIAL PRIMARY KEY, "
            "date TIMESTAMP NOT NULL DEFAULT now(), "
            "conteneur TEXT NOT NULL)"
        )
        conn.execute("INSERT INTO visites (conteneur) VALUES (%s)", (socket.gethostname(),))
        total = conn.execute("SELECT count(*) FROM visites").fetchone()[0]
        dernieres = conn.execute(
            "SELECT to_char(date, 'YYYY-MM-DD HH24:MI:SS'), conteneur "
            "FROM visites ORDER BY id DESC LIMIT 5"
        ).fetchall()
    return total, dernieres


@app.get("/")
def accueil():
    lignes = [
        f"Compteur (volume)  : {incrementer_compteur()}",
        f"Servi par          : {socket.gethostname()}",
    ]
    try:
        total, dernieres = enregistrer_visite()
        lignes.append(f"Visites (base)     : {total}")
        lignes.append("Dernières visites  :")
        lignes += [f"  {date}  {conteneur}" for date, conteneur in dernieres]
        code = 200
    except psycopg.Error as erreur:
        app.logger.error("Base de données : %s", erreur)
        lignes.append("Visites (base)     : base de données injoignable")
        code = 503
    return "\n".join(lignes) + "\n", code, {"Content-Type": "text/plain; charset=utf-8"}


@app.get("/sante")
def sante():
    """Utilisé par le healthcheck : ne touche ni au compteur ni à la base."""
    return "ok\n"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

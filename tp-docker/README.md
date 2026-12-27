# TP Docker : images, stockage, réseaux et Swarm

**Auteur :** Nasrallah_Mohamed_Youssef
**Image publiée :** <https://hub.docker.com/r/PSEUDO_DOCKERHUB/mon-app>

| Dossier | Contenu |
|---|---|
| [`atelier-1/app`](atelier-1/app) | Application Flask, `.dockerignore`, image publiée sur Docker Hub |
| [`atelier-1/ping`](atelier-1/ping) | `ENTRYPOINT` et `CMD` |
| [`atelier-1/couches`](atelier-1/couches) | Effet des couches sur la taille d'une image |
| [`atelier-1/go`](atelier-1/go) | Build multi-étapes |
| [`atelier-2/monapp`](atelier-2/monapp) | Compteur dans un volume, base PostgreSQL, Compose et Swarm |

Prérequis : Docker avec Compose v2. Les commandes sont écrites pour un terminal bash (Linux, macOS, WSL ou Git Bash) et partent de la racine du dépôt.

---

## Atelier 1 : construire et publier ses images

### app

```bash
docker build -t mon-app:1.0 atelier-1/app
docker run -d --name mon-app -p 8000:5000 mon-app:1.0
curl http://localhost:8000
docker rm -f mon-app
```

- `requirements.txt` est copié avant le code : si seul `app.py` change, l'installation des dépendances reste en cache.
- L'application tourne avec un utilisateur non-root.
- Le `.dockerignore` écarte du contexte de build les fichiers inutiles ou sensibles (`.git`, `.env`, `.venv`…).

![Construction et exécution de app](captures/01-app.png)

**Publication sur Docker Hub :**

```bash
docker login
docker tag mon-app:1.0 PSEUDO_DOCKERHUB/mon-app:1.0
docker push PSEUDO_DOCKERHUB/mon-app:1.0
```

Pour lancer l'image publiée, sans la construire :

```bash
docker run --rm -p 8000:5000 PSEUDO_DOCKERHUB/mon-app:1.0
```

![Image publiée sur Docker Hub](captures/02-dockerhub.png)

### ping

```bash
docker build -t mon-ping atelier-1/ping
docker run --rm mon-ping            # ping -c 4 localhost
docker run --rm mon-ping 8.8.8.8    # ping -c 4 8.8.8.8
```

`ENTRYPOINT` fixe la commande. `CMD` donne l'argument par défaut, que l'on remplace en ajoutant un argument à `docker run`.

![Résultat de ping](captures/03-ping.png)

### couches

```bash
docker build -t couches:avant -f atelier-1/couches/Dockerfile.avant atelier-1/couches
docker build -t couches:apres atelier-1/couches
docker images couches
docker history couches:avant
docker history couches:apres
```

Les deux images créent un fichier de 50 Mo, calculent son empreinte, puis le suppriment.

- `avant` utilise trois `RUN` : le fichier est masqué par la dernière couche, mais ses 50 Mo restent dans la première.
- `apres` fait tout dans un seul `RUN` : le fichier n'est enregistré dans aucune couche.

![Comparaison des tailles et des couches](captures/04-couches.png)

### go

```bash
docker build -t mon-go atelier-1/go
docker run --rm mon-go
docker images mon-go
```

La première étape compile le programme avec l'image `golang`. La seconde part de `scratch`, une image vide, et ne reçoit que le binaire. L'image finale ne pèse que quelques Mo, sans compilateur ni code source.

![Exécution et taille de l'image Go](captures/05-go.png)

---

## Atelier 2 : stockage et réseaux

À chaque visite, `monapp` :

1. augmente un **compteur** écrit dans `/data/compteur.txt`, sur le volume `compteur` ;
2. enregistre la visite dans une **base PostgreSQL**, dont les données sont sur le volume `donnees-db`.

```text
navigateur ──8080──> web ──réseau backend (interne)──> db
                      │                                 │
               volume compteur                  volume donnees-db
```

### Lancer avec Compose

```bash
cd atelier-2/monapp
cp .env.example .env        # puis modifier le mot de passe
docker compose up -d --build
docker compose ps
curl http://localhost:8080
```

![monapp en fonctionnement](captures/06-monapp.png)

### Vérifier que les données sont conservées

```bash
docker compose down         # supprime les conteneurs, pas les volumes
docker compose up -d
curl http://localhost:8080  # le compteur continue
docker compose exec db psql -U monapp -d monapp -c "SELECT * FROM visites;"
```

![Le compteur continue après la recréation des conteneurs](captures/07-persistance.png)

Pour tout supprimer, données comprises : `docker compose down -v`.

### La même chose sans Compose

```bash
docker build -t monapp:1.0 .
docker network create monapp-net
docker volume create compteur
docker volume create donnees-db

docker run -d --name db --network monapp-net \
  -e POSTGRES_DB=monapp -e POSTGRES_USER=monapp -e POSTGRES_PASSWORD=changez-moi \
  -v donnees-db:/var/lib/postgresql/data postgres:17-alpine

docker run -d --name web --init --network monapp-net -p 8080:5000 \
  -e DB_HOST=db -e DB_PASSWORD=changez-moi \
  -v compteur:/data monapp:1.0
```

Arrêter d'abord la version Compose, qui utilise aussi le port 8080. Nettoyage :

```bash
docker rm -f web db
docker network rm monapp-net
docker volume rm compteur donnees-db
```

### Choix techniques

- **Réseau défini par l'utilisateur** : Docker y fournit un DNS, donc `web` joint la base par son nom, `db`, sans adresse IP.
- **Base isolée** : `db` ne publie aucun port et n'est reliée qu'au réseau `backend`, déclaré `internal`.
- **Volumes nommés** : les données survivent à la suppression des conteneurs.
- **Ordre de démarrage** : `web` attend que le healthcheck de `db` réussisse.
- **Mot de passe hors du dépôt** : il est lu dans `.env`, ignoré par Git.
- **Verrou sur le compteur** : deux visites simultanées ne peuvent pas lire puis écrire la même valeur.

---

## Bonus : monapp avec Docker Swarm

Arrêter d'abord la version Compose (`docker compose down`), puis, depuis `atelier-2/monapp` :

```bash
docker swarm init
docker build -t monapp:1.0 .
printf 'mon-mot-de-passe' | docker secret create db_password -
docker stack deploy -c stack.yaml monapp-swarm
docker service ls
```

Attendre que `web` affiche `3/3`, puis envoyer plusieurs requêtes. La ligne « Servi par » change, car Swarm répartit les visites entre les réplicas :

```bash
for i in 1 2 3 4 5 6; do curl -s http://localhost:8080 | head -n 2; done
```

![Services Swarm et répartition des requêtes](captures/08-swarm.png)

### Montée en charge, réparation et mise à jour

```bash
# Passer à 5 réplicas
docker service scale monapp-swarm_web=5

# Supprimer un conteneur : Swarm le remplace
docker rm -f $(docker ps -q -f name=monapp-swarm_web | head -n 1)
docker service ps monapp-swarm_web

# Mise à jour progressive, puis retour en arrière
docker build -t monapp:1.1 .
docker service update --image monapp:1.1 monapp-swarm_web
docker service rollback monapp-swarm_web
```

![Remplacement automatique d'un conteneur](captures/09-swarm-reparation.png)

### Choix pour Swarm

- **Fichier `stack.yaml` séparé** : Swarm ne construit pas d'image et ignore les conditions de `depends_on`. Si la base n'est pas encore prête, l'application répond 503, puis fonctionne dès que la base accepte les connexions.
- **3 réplicas pour `web`, 1 pour `db`** : plusieurs PostgreSQL ne peuvent pas partager le même dossier de données.
- **Secret Swarm** : le mot de passe est monté dans `/run/secrets/db_password` ; il n'apparaît ni dans le fichier ni dans les variables d'environnement.
- **Mise à jour `start-first`** : le nouveau conteneur démarre avant l'arrêt de l'ancien, un réplica à la fois, avec retour en arrière automatique en cas d'échec.
- **Réseaux `overlay`** : ils relient les services même s'ils sont sur des machines différentes.

**Limite :** un volume local n'existe que sur une machine. Les services sont donc placés sur un nœud manager, et ce fichier est prévu pour un seul manager. Avec plusieurs, il faudrait un stockage partagé (NFS, par exemple) ou garder le compteur uniquement en base.

### Nettoyage

```bash
docker stack rm monapp-swarm
docker secret rm db_password
docker volume rm monapp-swarm_compteur monapp-swarm_donnees-db   # après l'arrêt des conteneurs
docker swarm leave --force
```

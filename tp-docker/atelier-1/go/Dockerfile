# Étape 1 : compilation, avec toute la chaîne d'outils Go
FROM golang:1.25-alpine AS build
WORKDIR /src
COPY go.mod main.go ./
# CGO_ENABLED=0 : binaire statique, qui ne dépend d'aucune bibliothèque système
RUN CGO_ENABLED=0 go build -ldflags="-s -w" -o /bonjour .

# Étape 2 : image finale vide, qui ne reçoit que le binaire
FROM scratch
COPY --from=build /bonjour /bonjour
# Utilisateur non-root (numérique, car scratch n'a pas de /etc/passwd)
USER 1000
ENTRYPOINT ["/bonjour"]

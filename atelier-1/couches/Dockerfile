# Version finale : création, utilisation et suppression dans la même couche
FROM alpine:3.22

RUN dd if=/dev/urandom of=/tmp/gros-fichier bs=1M count=50 \
    && sha256sum /tmp/gros-fichier > /empreinte.txt \
    && rm /tmp/gros-fichier

CMD ["cat", "/empreinte.txt"]

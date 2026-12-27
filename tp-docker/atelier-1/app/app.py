import os
import socket

from flask import Flask

app = Flask(__name__)


@app.get("/")
def accueil():
    message = os.environ.get("MESSAGE", "Bonjour depuis Docker !")
    return f"{message}\nConteneur : {socket.gethostname()}\n", {
        "Content-Type": "text/plain; charset=utf-8"
    }


if __name__ == "__main__":
    # 0.0.0.0 : sinon l'application n'est joignable que depuis le conteneur
    app.run(host="0.0.0.0", port=5000)

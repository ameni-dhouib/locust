"""API FastAPI du TP5 (déploiement sur Azure).

Lancer en local : uvicorn main:app --reload --port 8008
"""
import os
import socket

from fastapi import FastAPI, HTTPException

APP_VERSION = os.getenv("APP_VERSION", "dev")

app = FastAPI(title="TP5 - Azure", version=APP_VERSION)


def get_ip():
    """Retourne l'IP de l'interface connectée à internet."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))  # aucun paquet n'est réellement envoyé
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


@app.get("/")
def read_root():
    """Vérifie que l'API fonctionne."""
    return {"message": "it works !", "version": APP_VERSION}


@app.get("/greeting")
def greet(name: str):
    """Salue l'utilisateur et donne le hostname et l'IP du serveur."""
    return {
        "message": f"Hello, {name}",
        "hostname": socket.gethostname(),
        "IP": get_ip(),
    }


@app.get("/addition")
def addition(a: int, b: int):
    """Retourne a + b."""
    return {"result": a + b}


@app.get("/multiplication")
def multiplication(a: int, b: int):
    """Retourne a * b."""
    return {"result": a * b}


@app.get("/soustraction")
def soustraction(a: int, b: int):
    """Retourne a - b."""
    return {"result": a - b}


@app.get("/division")
def division(a: float, b: float):
    """Retourne a / b, erreur 400 si b vaut 0."""
    if b == 0:
        raise HTTPException(status_code=400, detail="Division par zéro impossible")
    return {"result": a / b}

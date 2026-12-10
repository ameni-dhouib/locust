"""Tests unitaires de l'API du TP5."""
from unittest.mock import patch

from fastapi.testclient import TestClient

import main
from main import app

client = TestClient(app)


def test_root():
    """Teste l'endpoint racine."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "it works !"


def test_greeting():
    """Teste l'endpoint greeting."""
    response = client.get("/greeting?name=Ameni")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Hello, Ameni"
    assert "hostname" in data
    assert "IP" in data


def test_addition():
    """Teste l'endpoint addition."""
    response = client.get("/addition?a=2&b=3")
    assert response.status_code == 200
    assert response.json() == {"result": 5}


def test_multiplication():
    """Teste l'endpoint multiplication."""
    response = client.get("/multiplication?a=4&b=5")
    assert response.status_code == 200
    assert response.json() == {"result": 20}


def test_soustraction():
    """Teste l'endpoint soustraction."""
    response = client.get("/soustraction?a=10&b=3")
    assert response.status_code == 200
    assert response.json() == {"result": 7}


def test_soustraction_negative():
    """Teste une soustraction au résultat négatif."""
    response = client.get("/soustraction?a=3&b=10")
    assert response.json() == {"result": -7}


def test_division():
    """Teste l'endpoint division."""
    response = client.get("/division?a=10&b=4")
    assert response.status_code == 200
    assert response.json() == {"result": 2.5}


def test_division_par_zero():
    """Teste la division par zéro (erreur 400)."""
    response = client.get("/division?a=10&b=0")
    assert response.status_code == 400
    assert response.json()["detail"] == "Division par zéro impossible"


def test_get_ip_ok():
    """Teste get_ip quand la connexion réussit."""
    with patch("main.socket.socket") as mock_socket:
        mock_socket.return_value.getsockname.return_value = ("10.0.0.5", 1234)
        assert main.get_ip() == "10.0.0.5"


def test_get_ip_fallback():
    """Teste get_ip quand la connexion échoue."""
    with patch("main.socket.socket") as mock_socket:
        mock_socket.return_value.connect.side_effect = OSError
        assert main.get_ip() == "127.0.0.1"

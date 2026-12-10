"""Test de stress : montée en charge par paliers (LoadTestShape).

Le nombre d'utilisateurs augmente par paliers pour trouver la limite de l'API,
puis redescend pour vérifier qu'elle récupère.

    locust -f locustfile_stress.py --host http://127.0.0.1:8000 --headless
"""
from locust import LoadTestShape

from locustfile import ApiUser  # noqa: F401  (réutilise les mêmes scénarios)


class PaliersShape(LoadTestShape):
    """Chaque palier : (fin du palier en secondes, utilisateurs, arrivées par seconde)."""

    paliers = [
        (20, 50, 10),
        (40, 150, 20),
        (60, 300, 30),
        (80, 500, 50),
        (100, 50, 50),   # redescente : l'API doit se rétablir
    ]

    def tick(self):
        t = self.get_run_time()
        for fin, users, spawn_rate in self.paliers:
            if t < fin:
                return users, spawn_rate
        return None  # fin du test

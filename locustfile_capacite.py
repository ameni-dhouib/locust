"""Test de capacité : utilisateurs sans temps de pause.

Chaque utilisateur enchaîne les requêtes sans attendre, pour mesurer le débit
maximal (requêtes/s) que l'API peut absorber. Sert à comparer 1 worker uvicorn
et 4 workers.

    locust -f locustfile_capacite.py --host http://127.0.0.1:8000 --headless -u 200 -r 50 -t 45s
"""
from locust import constant

from locustfile import ApiUser


class RafaleUser(ApiUser):
    """Mêmes tâches qu'ApiUser, mais sans pause entre les requêtes."""

    wait_time = constant(0)


# On n'expose que RafaleUser à Locust (ApiUser est importé seulement comme base).
del ApiUser

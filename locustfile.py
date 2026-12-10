"""Tests de performance et de charge de l'API FastAPI (TP5) avec Locust.

Lancement avec interface web :
    locust -f locustfile.py --host http://127.0.0.1:8000
    puis ouvrir http://localhost:8089

Lancement sans interface (voir run_tests.ps1 pour les scénarios complets) :
    locust -f locustfile.py --host http://127.0.0.1:8000 --headless -u 50 -r 10 -t 1m
"""
import random

from locust import HttpUser, between, events, task

# Seuils de qualité : si l'un d'eux est dépassé, Locust se termine avec le code 1
# (utile pour faire échouer un pipeline CI/CD).
SEUIL_TAUX_ERREUR = 0.01      # 1 % de requêtes en échec au maximum
SEUIL_P95_MS = 500            # 95 % des requêtes en moins de 500 ms
SEUIL_MOYENNE_MS = 200        # temps de réponse moyen < 200 ms


class ApiUser(HttpUser):
    """Utilisateur virtuel qui appelle les différentes routes de l'API.

    Le poids passé à @task fixe la fréquence relative de chaque appel.
    """

    wait_time = between(1, 3)  # pause de 1 à 3 s entre deux actions

    @task(3)
    def accueil(self):
        with self.client.get("/", name="GET /", catch_response=True) as r:
            if r.status_code != 200 or r.json().get("message") != "it works !":
                r.failure(f"Réponse inattendue : {r.status_code} {r.text}")

    @task(2)
    def greeting(self):
        nom = random.choice(["Ali", "Sara", "Yasmine", "Omar", "Lina"])
        with self.client.get(f"/greeting?name={nom}", name="GET /greeting",
                             catch_response=True) as r:
            if r.status_code != 200 or r.json().get("message") != f"Hello, {nom}":
                r.failure(f"Réponse inattendue : {r.status_code} {r.text}")

    @task(3)
    def addition(self):
        self._operation("addition", lambda a, b: a + b)

    @task(2)
    def multiplication(self):
        self._operation("multiplication", lambda a, b: a * b)

    @task(2)
    def soustraction(self):
        self._operation("soustraction", lambda a, b: a - b)

    @task(2)
    def division(self):
        a, b = random.randint(1, 1000), random.randint(1, 100)
        with self.client.get(f"/division?a={a}&b={b}", name="GET /division",
                             catch_response=True) as r:
            if r.status_code != 200 or abs(r.json()["result"] - a / b) > 1e-9:
                r.failure(f"Résultat faux : {r.text}")

    @task(1)
    def division_par_zero(self):
        """Cas d'erreur volontaire : l'API doit répondre 400, ce n'est pas un échec."""
        with self.client.get("/division?a=1&b=0", name="GET /division (b=0)",
                             catch_response=True) as r:
            if r.status_code == 400:
                r.success()
            else:
                r.failure(f"400 attendu, reçu {r.status_code}")

    def _operation(self, route, attendu):
        a, b = random.randint(-1000, 1000), random.randint(-1000, 1000)
        with self.client.get(f"/{route}?a={a}&b={b}", name=f"GET /{route}",
                             catch_response=True) as r:
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
            elif r.json().get("result") != attendu(a, b):
                r.failure(f"Résultat faux : {r.text}")


@events.quitting.add_listener
def verifier_seuils(environment, **_kwargs):
    """Vérifie les seuils de qualité à la fin du test et fixe le code de sortie."""
    stats = environment.stats.total
    if stats.num_requests == 0:
        return
    p95 = stats.get_response_time_percentile(0.95)
    erreurs = []
    if stats.fail_ratio > SEUIL_TAUX_ERREUR:
        erreurs.append(f"taux d'erreur {stats.fail_ratio:.2%} > {SEUIL_TAUX_ERREUR:.0%}")
    if p95 > SEUIL_P95_MS:
        erreurs.append(f"p95 {p95:.0f} ms > {SEUIL_P95_MS} ms")
    if stats.avg_response_time > SEUIL_MOYENNE_MS:
        erreurs.append(f"moyenne {stats.avg_response_time:.0f} ms > {SEUIL_MOYENNE_MS} ms")

    if erreurs:
        print("SEUILS DEPASSES : " + " ; ".join(erreurs))
        environment.process_exit_code = 1
    else:
        print(f"SEUILS RESPECTES : erreurs {stats.fail_ratio:.2%}, "
              f"moyenne {stats.avg_response_time:.0f} ms, p95 {p95:.0f} ms")
        environment.process_exit_code = 0

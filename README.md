# Projet DevOps – Tests de performance et de charge avec Locust

Application testée : l'API FastAPI développée en TP (dossier [`app/`](app/), reprise du TP5).

## 1. Présentation de Locust

[Locust](https://locust.io) est un outil open source de **test de charge** écrit en Python.
On décrit le comportement d'un utilisateur dans un fichier Python (`locustfile.py`), puis Locust
simule des centaines ou des milliers de ces utilisateurs en parallèle et mesure :

- le nombre de requêtes par seconde (débit) ;
- les temps de réponse (moyenne, médiane, percentiles p95 / p99) ;
- le taux d'erreurs.

**Pourquoi c'est utile en DevOps :**

| Besoin | Ce que Locust apporte |
|---|---|
| Savoir si l'application tient la charge prévue | Test de charge à N utilisateurs pendant une durée donnée |
| Trouver la limite de l'application | Test de stress par paliers et test de capacité |
| Éviter les régressions de performance | Seuils automatiques (code de sortie 1), utilisables en CI/CD |
| Générer beaucoup de trafic | Mode distribué : 1 master + N workers |

Points forts : scénarios en Python pur (pas de XML ni de GUI), interface web temps réel,
mode headless pour l'automatisation, rapports HTML et CSV.

Types de tests réalisés dans ce projet :

- **Smoke test** : quelques utilisateurs, vérifie que tout fonctionne.
- **Test de charge** : charge « normale » maintenue dans le temps.
- **Test de stress** : montée par paliers jusqu'à 500 utilisateurs puis redescente.
- **Test de capacité** : utilisateurs sans pause pour mesurer le débit maximal.

## 2. Structure du projet

```
Projet-Locust/
├── app/                     # API FastAPI (TP5) + tests unitaires + Dockerfile
│   ├── main.py
│   ├── test_main.py
│   └── Dockerfile           # image déployée en local (section 5.3)
├── locustfile.py            # scénario principal (ApiUser) + seuils de qualité
├── locustfile_stress.py     # test de stress par paliers (LoadTestShape)
├── locustfile_capacite.py   # test de capacité (aucune pause entre requêtes)
├── locust.conf              # configuration par défaut de Locust
├── run_tests.ps1            # lance tous les scénarios et produit les rapports
├── requirements.txt
└── rapports/                # rapports HTML + CSV générés
```

## 3. Installation

Prérequis : Python 3.10 ou plus récent (Locust 2.x ne supporte plus Python 3.9).

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\locust --version
```

> Sur un réseau dont le HTTPS est inspecté (proxy, antivirus), `pip` échoue avec
> `CERTIFICATE_VERIFY_FAILED`. Solution : utiliser le magasin de certificats Windows
> avec `pip install --use-feature=truststore -r requirements.txt`.

Vérifier l'application avant de la tester en charge :

```powershell
cd app
..\.venv\Scripts\python -m pytest -v     # 10 tests passent
..\.venv\Scripts\uvicorn main:app --port 8000
```

## 4. Mise en œuvre

### 4.1 Le scénario utilisateur (`locustfile.py`)

La classe `ApiUser` hérite de `HttpUser`. Chaque méthode décorée par `@task(poids)` est
une action. Le poids fixe la fréquence relative :

| Tâche | Poids | Vérification |
|---|---|---|
| `GET /` | 3 | message = « it works ! » |
| `GET /greeting?name=…` | 2 | message = « Hello, <nom> » |
| `GET /addition` | 3 | résultat = a + b |
| `GET /multiplication` | 2 | résultat = a × b |
| `GET /soustraction` | 2 | résultat = a − b |
| `GET /division` | 2 | résultat = a / b |
| `GET /division?b=0` | 1 | **400 attendu** (cas d'erreur volontaire) |

- `wait_time = between(1, 3)` : un utilisateur réel fait une pause de 1 à 3 s entre deux actions.
- `catch_response=True` permet de **vérifier le contenu** de la réponse et pas seulement le code
  HTTP. Un résultat de calcul faux est compté comme un échec.
- La division par zéro renvoie 400 : c'est le comportement attendu, donc on le marque comme succès.

### 4.2 Seuils de qualité automatiques

À la fin du test, un listener sur l'événement `quitting` vérifie trois seuils :

| Seuil | Valeur |
|---|---|
| Taux d'erreur | ≤ 1 % |
| Temps de réponse p95 | ≤ 500 ms |
| Temps de réponse moyen | ≤ 200 ms |

Si un seuil est dépassé, Locust se termine avec le **code de sortie 1**, ce qui ferait échouer
un job de pipeline CI/CD.

### 4.3 Test de stress (`locustfile_stress.py`)

Une `LoadTestShape` pilote le nombre d'utilisateurs dans le temps :

| Temps | Utilisateurs |
|---|---|
| 0–20 s | 50 |
| 20–40 s | 150 |
| 40–60 s | 300 |
| 60–80 s | 500 |
| 80–100 s | 50 (retour au calme) |

### 4.4 Test de capacité (`locustfile_capacite.py`)

`RafaleUser` reprend les tâches d'`ApiUser` avec `wait_time = constant(0)` : chaque utilisateur
enchaîne les requêtes sans pause, pour mesurer le débit maximal.

## 5. Exécution des tests

### 5.1 Avec l'interface web

```powershell
.\.venv\Scripts\locust -f locustfile.py
```

Ouvrir http://localhost:8089, saisir le nombre d'utilisateurs et le taux d'arrivée, puis cliquer
sur **Start**. Les onglets *Statistics*, *Charts* et *Failures* se mettent à jour en temps réel.
L'onglet *Download Data* permet d'exporter le rapport HTML.

### 5.2 En ligne de commande (headless)

L'API doit tourner sur le port 8000 (`cd app ; ..\.venv\Scripts\uvicorn main:app --port 8000`).

```powershell
.\run_tests.ps1                         # smoke + charge + stress
.\run_tests.ps1 capacite -Workers 1     # API lancée avec 1 worker
.\run_tests.ps1 capacite -Workers 4     # API relancée avec --workers 4
.\run_tests.ps1 distribue               # Locust en mode master + 4 workers
```

Chaque scénario produit dans `rapports/` un rapport HTML (graphiques) et des CSV.

> **Piège rencontré :** sous Windows, `localhost` est d'abord résolu en IPv6 (`::1`),
> alors qu'uvicorn n'écoute qu'en IPv4. Chaque nouvelle connexion attend alors ~2 s avant de
> se rabattre sur IPv4. Le premier smoke test affichait un p95 de **2 076 ms**, uniquement à
> cause de ce délai. En ciblant `http://127.0.0.1:8000`, le p95 tombe à **31 ms**.

### 5.3 Déploiement Docker local et tests contre le conteneur

L'API est aussi déployée telle qu'elle serait livrée : dans un conteneur Docker construit à
partir du [`Dockerfile`](app/Dockerfile) du TP5.

```powershell
# Build (le certificat racine du proxy/antivirus est passé en secret BuildKit,
# il n'est jamais copié dans l'image)
docker build --secret id=extra_ca,src=..\TP4\exercice2\ca.pem --build-arg APP_VERSION=docker-1.0 -t projet-locust-api:1.0 .\app

# Lancement : port 80 du conteneur publié sur le port 8888 de la machine
docker run -d --name api-locust -p 8888:80 projet-locust-api:1.0
curl.exe http://127.0.0.1:8888/          # {"message":"it works !","version":"docker-1.0"}

# Mêmes scénarios Locust, contre le conteneur (rapports préfixés par docker-)
.\run_tests.ps1 smoke  -Cible docker
.\run_tests.ps1 charge -Cible docker
.\run_tests.ps1 stress -Cible docker
docker stats api-locust --no-stream      # CPU / mémoire du conteneur pendant le test

# Nettoyage
docker rm -f api-locust
```

> Les ports 8080 et 8090 sont déjà pris sur la machine de test (listener Oracle et nginx).
> C'est pour cela que le conteneur est publié sur le port 8888.

## 6. Résultats

Mesures réalisées sur un portable Intel Core i5-1235U (10 cœurs), avec l'API et Locust
sur la même machine.

| Scénario | Utilisateurs | Requêtes | Échecs | Débit (req/s) | Moyenne | Médiane | p95 | Seuils |
|---|---|---|---|---|---|---|---|---|
| 01 Smoke | 5 | 73 | 0 % | 2,5 | 13 ms | 10 ms | 31 ms | ✅ |
| 02 Charge | 100 | 2 921 | 0 % | 49 | 15 ms | 13 ms | 29 ms | ✅ |
| 03 Stress | 50 → 500 → 50 | 11 118 | 0 % | 111 | 19 ms | 14 ms | 46 ms | ✅ |
| 04 Capacité, 1 worker uvicorn | 200 sans pause | 20 629 | 0 % | 461 | 308 ms | 270 ms | 630 ms | ❌ |
| 04 Capacité, 4 workers uvicorn | 200 sans pause | 19 352 | 0 % | 435 | 364 ms | 370 ms | 560 ms | ❌ |
| 05 Capacité, Locust distribué (4 workers) | 200 sans pause | 20 672 | 0 % | 461 | 282 ms | 240 ms | 660 ms | ❌ |

### API déployée dans Docker (port 8888)

| Scénario | Requêtes | Échecs | Débit | Moyenne | p95 | Seuils |
|---|---|---|---|---|---|---|
| Smoke (5 utilisateurs) | 69 | 0 % | 2,5 req/s | 18 ms | 49 ms | ✅ |
| Charge (100 utilisateurs) | 2 876 | 0 % | 49 req/s | 20 ms | 40 ms | ✅ |
| Stress (50 → 500 → 50) | 11 054 | 0 % | 110 req/s | 40 ms | 160 ms | ✅ |

Au plus fort du stress test (500 utilisateurs), `docker stats` indique 57 % d'un cœur CPU et
45 Mo de RAM pour le conteneur. L'image livrée tient la charge sans erreur. Le temps de
réponse est un peu plus élevé qu'en lancement direct (p95 160 ms contre 46 ms en stress) :
chaque requête traverse la redirection de port de Docker Desktop (WSL 2). Ces tests ont été
faits sur batterie, la comparaison reste donc indicative.

### Analyse

- **En charge réaliste (avec pauses), l'API est très à l'aise.** Même à 500 utilisateurs
  simultanés, le p95 reste sous 50 ms et aucune requête n'échoue. L'API récupère immédiatement
  quand la charge redescend.
- **Toutes les réponses sont correctes.** Les vérifications de contenu (résultats des calculs)
  n'ont détecté aucune erreur sur plus de 75 000 requêtes au total.
- **La limite se situe autour de 460 requêtes/s.** Au-delà, les requêtes font la queue : le temps
  de réponse moyen passe de ~15 ms à ~300 ms et les seuils de qualité sont dépassés (code de sortie 1).
- **Ni 4 workers uvicorn, ni 4 injecteurs Locust ne font monter ce plafond.** Le CPU n'est donc
  ni côté API, ni côté Locust, le facteur limitant. Comme l'injecteur et l'API partagent la même
  machine et la même pile réseau Windows, la limite vient très probablement de l'environnement
  de test lui-même. Pour mesurer la capacité réelle, il faudrait lancer Locust depuis une autre
  machine, ou tester l'API déployée (conteneur Linux / VM Azure du TP5).

## 7. Captures d'écran à fournir dans le rapport

1. `locust --version` et `pip install` réussis.
2. `pytest -v` : les 10 tests unitaires de l'API passent.
3. L'API lancée (`uvicorn`) et http://127.0.0.1:8000/docs.
4. L'interface web Locust : formulaire de démarrage (http://localhost:8089).
5. Onglet *Statistics* pendant un test.
6. Onglet *Charts* (requêtes/s, temps de réponse, nombre d'utilisateurs).
7. Sortie de `run_tests.ps1` avec « SEUILS RESPECTES » et le code de sortie 0.
8. Le rapport `rapports/03-stress.html` (graphique en paliers).
9. Le rapport d'un test de capacité avec « SEUILS DEPASSES » et le code de sortie 1.
10. Le piège IPv6 : le smoke test sur `localhost` (p95 ≈ 2 s) comparé à celui sur `127.0.0.1`.

# Lance les scénarios de test Locust en mode headless et range les rapports
# (HTML + CSV) dans le dossier rapports/.
#
# Prérequis : l'API tourne sur http://127.0.0.1:8000
#   cd app ; ..\.venv\Scripts\uvicorn main:app --port 8000
#
# Utilisation : .\run_tests.ps1            (tous les scénarios)
#               .\run_tests.ps1 smoke      (un seul scénario : smoke, charge, stress)
#               .\run_tests.ps1 capacite -Workers 4   (débit max, voir plus bas)
#
# Cible Docker : l'API tourne dans un conteneur publié sur le port 8888
#   docker run -d --name api-locust -p 8888:80 projet-locust-api:1.0
#   .\run_tests.ps1 smoke -Cible docker     (rapports préfixés par "docker-")

param([string]$Scenario = "all", [int]$Workers = 1, [string]$Cible = "local")

$locust = Join-Path $PSScriptRoot ".venv\Scripts\locust.exe"
if ($Cible -eq "docker") {
    $host_ = "http://127.0.0.1:8888"
    $prefixe = "docker-"
} else {
    $host_ = "http://127.0.0.1:8000"
    $prefixe = ""
}
$out    = Join-Path $PSScriptRoot "rapports"
New-Item -ItemType Directory -Force $out | Out-Null

function Invoke-Scenario($nom, $fichier, $extra) {
    $nom = "$prefixe$nom"
    Write-Host "`n=== Scenario : $nom ===" -ForegroundColor Cyan
    & $locust -f (Join-Path $PSScriptRoot $fichier) --host $host_ --headless `
        --html "$out\$nom.html" --csv "$out\$nom" --only-summary @extra
    Write-Host "Code de sortie : $LASTEXITCODE (0 = seuils respectes)"
}

# 1. Smoke test : peu d'utilisateurs, vérifie que tout répond correctement
if ($Scenario -in "all", "smoke") {
    Invoke-Scenario "01-smoke" "locustfile.py" @("-u", "5", "-r", "5", "-t", "30s")
}

# 2. Test de charge : charge normale attendue, maintenue 1 minute
if ($Scenario -in "all", "charge") {
    Invoke-Scenario "02-charge" "locustfile.py" @("-u", "100", "-r", "20", "-t", "1m")
}

# 3. Test de stress : paliers de 50 à 500 utilisateurs (LoadTestShape)
if ($Scenario -in "all", "stress") {
    Invoke-Scenario "03-stress" "locustfile_stress.py" @()
}

# 4. Test de capacite : 200 utilisateurs sans pause -> debit maximal.
#    A lancer une fois avec 1 worker uvicorn, puis avec 4 workers :
#      .\run_tests.ps1 capacite -Workers 1
#      .\run_tests.ps1 capacite -Workers 4
if ($Scenario -eq "capacite") {
    Invoke-Scenario "04-capacite-$($Workers)worker" "locustfile_capacite.py" @("-u", "200", "-r", "50", "-t", "45s")
}

# 5. Mode distribue : 1 master + 4 workers Locust (plusieurs processus injecteurs)
#      .\run_tests.ps1 distribue
if ($Scenario -eq "distribue") {
    $fichier = Join-Path $PSScriptRoot "locustfile_capacite.py"
    $procs = 1..4 | ForEach-Object {
        Start-Process $locust -ArgumentList "-f `"$fichier`" --worker --master-host 127.0.0.1" -WindowStyle Hidden -PassThru
    }
    Invoke-Scenario "05-capacite-distribue" "locustfile_capacite.py" @("--master", "--expect-workers", "4", "-u", "200", "-r", "50", "-t", "45s")
    Start-Sleep 3
    $procs | Where-Object { -not $_.HasExited } | Stop-Process -Force
}


import ast
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
CACHE = ROOT / ".cache"

QDRANT_URL = "http://localhost:6333"
OLLAMA_URL = "http://localhost:11434"

CORE_FILES = [
    "src/app.py",
    "src/agent.py",
    "src/config.py",
    "src/llm.py",
    "src/search.py",
    "src/ingest.py",
    "src/citations.py",
    "src/mcp_client.py",
    "src/mcp_server.py",
    "src/maintenance.py",
    "src/create_collections.py",
    "tests/eval_baseline.json",
]

OPTIONAL_FILES = [
    "src/diagnostic_agent.py",
    "src/vision.py",
    "src/ocr.py",
    "src/eval_retrieval.py",
    "src/test_agent.py",
    "src/test_agent_mcp.py",
    "src/test_citations.py",
    "src/test_security.py",
    "src/test_mcp.py",
    "requirements.txt",
    "requirements.lock.txt",
    "docker-compose.yml",
    ".gitignore",
    ".env",
]

errors = []
warnings = []
report = []


def out(message):
    print(message)
    report.append(message)


def good(message):
    out("[OK] " + message)


def bad(message):
    out("[PROBLEME] " + message)
    errors.append(message)


def warn(message):
    out("[ATTENTION] " + message)
    warnings.append(message)


def http_json(url, timeout=5):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "VigieSAN-Verdict"}
    )

    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def section(title):
    out("")
    out("=" * 65)
    out(title)
    out("=" * 65)


def check_files():
    section("1. VERIFICATION DES FICHIERS")

    for name in CORE_FILES:
        exists = (ROOT / name).is_file()

        if exists:
            good(name)
        else:
            bad("Fichier essentiel absent : " + name)

    for name in OPTIONAL_FILES:
        exists = (ROOT / name).is_file()

        if exists:
            good(name)
        else:
            warn("Fichier facultatif absent : " + name)


def check_python_syntax():
    section("2. VERIFICATION DE LA SYNTAXE PYTHON")

    files = list(SRC.glob("*.py"))

    if not files:
        bad("Aucun fichier Python trouvé dans src/")
        return

    for path in files:
        try:
            source = path.read_text(encoding="utf-8-sig")
            ast.parse(source, filename=str(path))
            good(path.name + " : syntaxe correcte")

        except Exception as exc:
            bad(path.name + " : " + repr(exc))


def check_agents():
    section("3. VERIFICATION DES AGENTS")

    agent_file = SRC / "agent.py"
    app_file = SRC / "app.py"

    if not agent_file.exists() or not app_file.exists():
        warn("Impossible de vérifier les connexions entre les agents.")
        return

    agent_text = agent_file.read_text(encoding="utf-8-sig")
    app_text = app_file.read_text(encoding="utf-8-sig")

    checks = {
        "Agent 2 - diagnostic_agent.py": (
            (SRC / "diagnostic_agent.py").exists()
            and "analyze_diagnostic" in agent_text
        ),
        "Agent 3 - vision.py": (
            (SRC / "vision.py").exists()
            and "analyze_photo" in app_text
        ),
        "Agent principal - LangGraph": (
            "StateGraph" in agent_text
        ),
    }

    for name, result in checks.items():
        if result:
            good(name + " : référence trouvée")
        else:
            warn(name + " : référence absente ou non détectée")


def check_qdrant():
    section("4. VERIFICATION DE QDRANT")

    try:
        request = urllib.request.Request(
            QDRANT_URL + "/healthz"
        )

        with urllib.request.urlopen(request, timeout=5) as response:
            health = response.read().decode("utf-8").strip()

        good("Qdrant répond : " + health)

        data = http_json(QDRANT_URL + "/collections")
        collections = data.get("result", {}).get("collections", [])
        names = [c.get("name") for c in collections]

        for name in ["maintidoc_text", "maintidoc_images"]:
            if name not in names:
                bad("Collection absente : " + name)
                continue

            details = http_json(
                QDRANT_URL + "/collections/" + name
            )

            result = details.get("result", {})
            count = result.get("points_count", 0)

            good(name + " : " + str(count) + " points indexés")

            if count == 0:
                warn(name + " est vide.")

    except Exception as exc:
        bad("Qdrant inaccessible : " + repr(exc))


def check_ollama():
    section("5. VERIFICATION D'OLLAMA")

    try:
        data = http_json(OLLAMA_URL + "/api/tags")

        models = [
            item.get("name", "")
            for item in data.get("models", [])
        ]

        good("Serveur Ollama accessible.")

        for model in models:
            out("  - " + model)

        expected = [
            "qwen2.5:3b",
            "qwen2.5vl:3b",
        ]

        for model in expected:
            found = any(
                item == model or item.startswith(model + ":")
                for item in models
            )

            if found:
                good("Modèle présent : " + model)
            else:
                warn("Modèle non détecté : " + model)

        if not models:
            warn("Aucun modèle Ollama installé.")

    except Exception as exc:
        bad("Ollama inaccessible : " + repr(exc))


def check_git():
    section("6. VERIFICATION DE GIT")

    try:
        result = subprocess.run(
            ["git", "status", "--short"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0:
            warn("Git n'est pas initialisé dans ce dossier.")
            return

        good("Dépôt Git détecté.")

        if result.stdout.strip():
            out("Fichiers modifiés ou non suivis :")
            out(result.stdout.strip())
        else:
            good("Aucune modification détectée.")

        tracked = subprocess.run(
            ["git", "ls-files"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10
        )

        tracked_files = tracked.stdout.splitlines()

        for protected in [".env", ".venv"]:
            exposed = any(
                item == protected or item.startswith(protected + "/")
                for item in tracked_files
            )

            if exposed:
                bad(protected + " est suivi par Git.")
            else:
                good(protected + " n'est pas suivi par Git.")

    except FileNotFoundError:
        warn("Git n'est pas installé ou n'est pas accessible.")

    except Exception as exc:
        warn("Vérification Git impossible : " + repr(exc))


def run_test(filename, timeout=180):
    path = SRC / filename

    if not path.exists():
        warn("Test absent : " + filename)
        return

    out("")
    out("Exécution de " + filename + " ...")

    start = time.time()

    try:
        result = subprocess.run(
            [sys.executable, str(path)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=timeout
        )

        elapsed = round(time.time() - start, 1)

        if result.stdout.strip():
            out(result.stdout.strip())

        if result.stderr.strip():
            out("Sortie complémentaire :")
            out(result.stderr.strip()[-3000:])

        if result.returncode == 0:
            good(
                filename + " terminé en "
                + str(elapsed) + " secondes."
            )
        else:
            bad(
                filename + " a échoué (code "
                + str(result.returncode) + ")."
            )

    except subprocess.TimeoutExpired:
        bad(filename + " : délai dépassé.")

    except Exception as exc:
        bad(filename + " : " + repr(exc))


def check_tests(full=False):
    section("7. TESTS DU PROJET")

    run_test("test_mcp.py")

    if full:
        run_test("test_citations.py")
        run_test("test_security.py")
        run_test("test_agent_mcp.py")


def check_evaluation():
    section("8. EVALUATION RAG")

    path = ROOT / "tests" / "eval_baseline.json"

    if not path.exists():
        warn("Fichier eval_baseline.json absent.")
        return

    try:
        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        if isinstance(data, list):
            good(
                "Fichier d'évaluation valide : "
                + str(len(data)) + " éléments."
            )

        elif isinstance(data, dict):
            good("Fichier d'évaluation JSON valide.")
            out("Clés : " + ", ".join(data.keys()))

        else:
            warn("Format d'évaluation inattendu.")

    except Exception as exc:
        bad("Erreur de lecture de l'évaluation : " + repr(exc))


def main():
    full = "--full" in sys.argv

    out("VIGIESAN - DIAGNOSTIC GLOBAL")
    out("Dossier : " + str(ROOT))
    out("Mode : " + ("COMPLET" if full else "RAPIDE"))

    check_files()
    check_python_syntax()
    check_agents()
    check_qdrant()
    check_ollama()
    check_git()
    check_tests(full)
    check_evaluation()

    section("9. VERDICT FINAL")

    out("Problèmes détectés : " + str(len(errors)))
    out("Avertissements : " + str(len(warnings)))

    if errors:
        out("VERDICT : DES CORRECTIONS SONT NECESSAIRES.")

    elif warnings:
        out("VERDICT : PROJET FONCTIONNEL, POINTS A VERIFIER.")

    else:
        out("VERDICT : TOUS LES CONTROLES SONT PASSES.")

    CACHE.mkdir(exist_ok=True)

    report_file = CACHE / "verdict.txt"

    report_file.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    out("")
    out("Rapport enregistré dans : " + str(report_file))


if __name__ == "__main__":
    main()

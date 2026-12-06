# Kaaru · API

- **But**: service FastAPI de QR codes dynamiques — le QR encode un slug court, la destination est modifiable sans réimprimer (README.md).

- **Où travailler**:
  - `app/main.py` : application FastAPI, endpoints `/api/links`, `/r/{slug}`, `/health`.
  - `app/qr_render.py` : rendu segno + Pillow et décodage de contrôle (zbar).
  - `app/store.py` : abstraction de stockage (mémoire ou Azure Tables/Blob/Queue).
  - `app/models.py` : schémas Pydantic du lien, du style et des événements de scan.
  - `app/services.py` : règles métier, génération du slug et contraste WCAG.
  - `app/worker.py` : agrégation des scans par jour et par référent.
  - `scripts/bootstrap_storage.py` : création des tables, conteneurs et file Azure.
  - `tests/` : pytest API, QR, rendu, file du worker.

- **Commandes utiles**:
  - `pip install -r requirements.txt -r requirements-dev.txt` : dépendances applicatives et de dev (README.md).
  - `uvicorn app.main:app --reload` : API locale sur http://127.0.0.1:8000 (README.md).
  - `pytest -v` : tests, sans service externe avec `STORE_BACKEND=memory` (README.md, pyproject.toml).
  - `ruff check app tests` : lint (README.md, pyproject.toml).
  - `python scripts/bootstrap_storage.py` : initialise le stockage Azurite/Azure (README.md).
  - `WORKER_RUN_ONCE=1 python -m app.worker` : un passage d'agrégation (README.md).
  - `docker compose up --build` : Azurite + API + worker (docker-compose.yml).
  - `sudo apt-get install -y libzbar0t64` : dépendance système pour décoder réellement les QR (README.md).

- **Conventions**:
  - Ruff: `line-length = 120`, cible `py312`, règles `E,F,I,B,UP,S` avec `S101` et `B008` ignorés (pyproject.toml).
  - pytest: `testpaths = ["tests"]`, `addopts = "-q"`, `pythonpath = ["."]` (pyproject.toml).
  - Commentaires et docstrings en français; commits `fix(worker): ...`, `fix(front): ...` avec numéro de PR (git log).
  - Aucun formateur configuré au-delà de `ruff check`.
  - Le QR encode toujours l'URL courte, jamais la destination (app/services.py).
  - L'aperçu et l'export passent par le rendu serveur `POST /api/preview` (README.md).

- **Ne pas toucher**:
  - `.env` et `.env.azurite` (créés depuis `.env.azurite.example`), jamais versionnés.
  - `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`.
  - `app/static/` : page statique servie par FastAPI, sans étape de build.
  - Aucune clé de compte réelle: `DefaultAzureCredential` + identités managées (README.md).

- **Vérifier avant de conclure**:
  - `pytest -v` puis `ruff check app tests`.

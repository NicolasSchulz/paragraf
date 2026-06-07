# Widerspruch

Widerspruch macht Verwaltungsrecht zugänglich: ein Open-Source-System, das Bürger*innen hilft, Verwaltungsbescheide zu verstehen und Widersprüche vorzubereiten.

Warum dieses Projekt?
- Viele Bescheide sind schwer verständlich — Health Literacy im Recht ist gering.
- Widerspruch automatisiert Informationsaufbereitung und liefert Quellen aus Gesetzen und Urteilen.

Architektur (Kurz):
- Modell: kontinuierlich weitertrainiert (continual pretraining), anschließend RAG (Retrieval-Augmented Generation) und gezieltes Fine-Tuning.

Schnellstart (5 Befehle):
1. `git clone <repo>`
2. `poetry install`
3. `cp .env.example .env` und passe Variablen an
4. `python -m scripts.scrape --source alle --limit 10 --resume`
5. `python -m scripts/process --source alle && python -m scripts.build_index`

Datenquellen:
- gesetze-im-internet.de (Public Domain)
- openjur.de (CC BY) — Quellenhinweis beachten

Haftungsausschluss
- Dieser Code liefert Rechtsinformationen, keine Rechtsberatung.

Contribution
- Pull-Requests willkommen. Bitte Issue anlegen für größere Änderungen.

Badges
- Python 3.11+ • License: MIT • Status: In Entwicklung

---

English

Widerspruch makes administrative law more accessible: an open-source system that helps citizens understand administrative decisions and prepare appeals.

Why this project?
- Many administrative decisions are hard to understand — legal health literacy is low.
- Widerspruch automates information preparation and provides sources from statutes and court decisions.

Architecture (short):
- Model: continuously pre-trained (continual pretraining), then used in a RAG (Retrieval-Augmented Generation) setup and refined with targeted fine-tuning.

Quickstart (5 commands):
1. `git clone <repo>`
2. `poetry install`
3. `cp .env.example .env` and adjust environment variables
4. `python -m scripts.scrape --source all --limit 10 --resume`
5. `python -m scripts/process --source all && python -m scripts.build_index`

Data sources:
- gesetze-im-internet.de (Public Domain)
- openjur.de (CC BY) — please respect attribution requirements

Disclaimer
- This code provides legal information, not legal advice.

Contributing
- Pull requests are welcome. Please open an issue for larger changes.

Badges
- Python 3.11+ • License: MIT • Status: In development

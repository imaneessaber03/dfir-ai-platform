# Architecture — état actuel et cible

## Implémentation actuelle (v0.1.0)
Monolithe modulaire Python. FastAPI sert aussi un frontend HTML/CSS/JS. Une seule application Docker, pas encore de conteneur Ollama.

```mermaid
flowchart TD
    U[Navigateur Windows localhost:8000] --> F[HTML CSS JS]
    F --> A[FastAPI Uvicorn]
    A --> C[Core Evidence UUID et SHA-256]
    C --> D[Disk analyzer]
    D --> T[The Sleuth Kit mmls fsstat fls]
    C --> V[(Volume evidence_data)]
    A --> V
```

| Composant | Fichier | Responsabilité |
|---|---|---|
| API | backend/main.py | GET /, GET /api/health, POST /api/disk/analyze |
| Evidence | backend/core/evidence.py | Extension, taille maximale 64 Mio à l'enregistrement, UUID, SHA-256, copie en mode 0400 |
| Disk | backend/modules/disk/analyzer.py | Appels TSK à arguments fixes, délai de 20 s par outil, statuts, contrôle SHA-256 |
| UI | backend/static/index.html | Importation, disponibilité des outils, résultats JSON |
| Stockage | volume evidence_data | /data/evidence et /data/reports |
| Déploiement | Dockerfile, docker-compose.yml | Python 3.12 slim-bookworm, TSK, e2fsprogs, utilisateur non-root, port local 8000, healthcheck |

Les formats acceptés sont .raw/.img/.dd. La validation par extension n'est pas une validation intégrale de la structure de l'image. L'API enregistre l'empreinte et la taille, lance les outils, recalcule l'empreinte et écrit le rapport JSON avec date UTC. Aucun fichier fourni n'est exécuté. Les sorties TSK sont limitées à 12000 caractères dans le rapport ; l'original intégral des sorties n'est pas conservé.

### Contrat actuel des résultats
evidence (id, name, size, sha256), analysis (status, observations, message), integrity_verified, created_at. Chaque observation contient tool, returncode et output. La preuve est horodatée au moment de création du rapport ; ce n'est pas une chronologie des événements disque.

## Architecture cible (non implémentée)
```mermaid
flowchart TD
    U[Interface web] --> API[Backend central FastAPI]
    API --> D[Disk TSK]
    API -.-> M[Memory Volatility 3]
    API -.-> N[Network TShark]
    D --> E[Artefacts normalisés et références]
    M -.-> E
    N -.-> E
    E -.-> AG[Agent IA contrôlé]
    AG -.-> L[Ollama service local]
    AG -.-> VA[Validateur de preuves]
    VA -.-> R[Rapport unifié]
```

Le moteur disque initial est le seul module fonctionnel au niveau du code. Les autres composants sont des extensions. L'agent doit utiliser uniquement des fonctions prédéfinies et des preuves normalisées, distinguer observations et hypothèses et refuser les références de preuve inconnues. Le modèle doit être choisi en fonction des performances mesurées avec 16 Go de RAM. SQLite/graphes/chronologie/PDF sont des possibilités à évaluer, pas des services déjà présents.

## Limites de sécurité et validation
Service local uniquement, non authentifié ; pas d'accès réseau public au moteur Docker, au socket Docker ou à des données réelles. Le contrôle strict de taille avant parsing multipart et les offsets des partitions restent à améliorer. Les images disque avec table de partitions ne sont pas entièrement traitées au décalage zéro. La validation réelle du conteneur et de TSK doit être faite avant d'étendre le système.

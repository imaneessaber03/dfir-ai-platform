# DFIR Intelligence Hub — Phase 1

Mini-projet académique de DFIR assisté par IA. Version 0.1.0 : socle initial.
Modules futurs : mémoire et réseau. Agent IA non encore implémenté.

## Installation

Prérequis : Docker Desktop, Docker Compose, Git, navigateur.
Dans le dossier du projet :

```powershell
docker compose config
docker compose up --build -d
docker compose ps
```

Ouvrir http://localhost:8000. Health : http://localhost:8000/api/health .
Créer l'image synthétique décrite dans datasets/README.md et l'importer dans l'interface.

## Vérifications

```powershell
docker compose logs app
docker compose exec app mmls -V
```

Tests unitaires localement (Python 3.12) :
```powershell
python -m unittest discover -s tests -v
```

## Arrêt

```powershell
docker compose down
```

Les preuves et rapports JSON restent dans le volume Docker. Ne pas utiliser de données réelles
ou sensibles. L'interface n'est pas authentifiée : uniquement localhost, environnement de TP.
Le code n'exécute jamais les fichiers importés. La limite d'enregistrement est de 64 Mio
(l'API n'impose pas encore une limite stricte avant réception du multipart).
La première intégration TSK est limitée aux images brutes ; pour les images partitionnées,
la sélection du décalage de partition reste à développer. Pas de timeline, agent IA ni PDF à ce stade.

## Architecture

Application FastAPI + interface HTML légère sur un même service pour limiter le temps de mise en place.
Le moteur disque est séparé dans backend/modules/disk ; core est partagé au sein des futurs modules.
Ollama sera intégré via un service distinct à l'étape suivante.

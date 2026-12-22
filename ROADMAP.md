# Feuille de route

Actualisée le 22 décembre 2026. Date de remise communiquée : 25 décembre 2026. Planning cible, pas une garantie de durée.

## P0 — 22 décembre : validation de l'existant avant développement
Depuis PowerShell Windows, dans le dossier local dfir-ai-platform (s'il est déjà cloné, ne pas recréer de copie) :
```powershell
git status --short --branch
git remote -v
git pull --ff-only
docker compose version
docker compose config
docker compose up --build -d
docker compose ps
Invoke-RestMethod http://localhost:8000/api/health
```
Si le working tree est modifié, examiner les changements et demander validation avant fusion ou écrasement. Si une commande échoue, s'arrêter et examiner l'erreur. Vérifier les logs avec docker compose logs --tail 100 app.
Critères : app healthy, API accessible, mmls/fsstat/fls visibles dans health. Générer ensuite l'image ext4 synthétique selon datasets/README.md, comparer le SHA-256 avec Get-FileHash -Algorithm SHA256, importer dans l'interface et vérifier les preuves et les rapports. mmls peut ne pas reconnaître de table car c'est une image de système de fichiers seule. Conserver les captures authentiques avec légendes. Ne pas exécuter les données importées.

## P1 — 23 décembre : agent IA
Après validation P0 : ajouter Ollama local en service distinct et sélectionner un modèle léger selon RAM et temps d'inférence. Normaliser les observations avec identifiants et références, agents/outils autorisés, retour structuré et validation d'identifiants. Tester absence de modèle, réponse invalide et références inexistantes. Ne déclarer aucun résultat IA simulé comme réel.
Si le temps le permet : gestion des offsets des partitions, timeline, graphiques et export lisible.

## P2 — 24 décembre : stabilisation et soutenance
Valider le parcours complet sur une image synthétique ; comparer l'analyse avec et sans IA ; mesurer les résultats réellement. Produire des captures du build, du conteneur, de l'import, des sorties TSK et de l'intervention IA. Rapport LaTeX, présentation et démonstration 8–10 minutes. Export PDF/HTML selon le temps restant et les fonctionnalités validées.
Le 25 décembre : remise. Ne pas élargir le périmètre au détriment d'une démonstration reproductible.

## Après la première version
Memory Forensics (Volatility 3), puis Network Forensics (TShark), puis corrélation globale sur des résultats normalisés. Évaluer SQLite lors de l'ajout de la gestion d'investigations. Mettre à jour PROGRESS.md et DECISIONS.md après chaque jalon.

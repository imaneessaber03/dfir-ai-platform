# Données de test

Ne pas déposer de données personnelles ni d'images de véritables disques dans Git.
Pour une petite image ext4 synthétique, depuis PowerShell après démarrage du conteneur :

```powershell
docker compose exec app sh -c 'mkdir -p /tmp/demo; echo "document fictif" > /tmp/demo/note.txt; truncate -s 8M /tmp/demo.img; mkfs.ext4 -q -F -d /tmp/demo /tmp/demo.img'
docker compose cp app:/tmp/demo.img ./datasets/demo.img
```

Il s'agit d'une image de système de fichiers, sans table de partitions : une erreur de mmls est donc attendue; fsstat et fls peuvent l'analyser si les outils fonctionnent. Aucun montage ni accès à un disque réel.

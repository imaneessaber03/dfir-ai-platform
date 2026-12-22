# Validation — initialisation (21 décembre 2026)

Tests effectués dans un environnement Python de développement hors Docker :
- trois tests unitaires d'intégrité, extension invalide, fichier vide ;
- parcours API : accueil, santé, import de preuve synthétique, SHA-256, persistance JSON et rejet d'extension interdite ;
- lecture syntaxique du fichier Compose avec PyYAML.

L'environnement ne possède ni Docker ni TSK. Les tests ne prouvent pas l'exécution dans
Docker, ni la validité de l'analyse forensique. Les captures de l'application seront
réalisées lors de la validation du déploiement.

Captures à réaliser sur Windows :
1. Arborescence projet : Visual Studio Code (explorateur).
2. Construction du conteneur : sortie de docker compose up --build -d.
3. État de santé : docker compose ps.
4. Interface : http://localhost:8000.
5. Analyse du fichier synthétique : résultat et empreinte SHA-256.

Les modules mémoire, réseau et agent IA sont réservés ; ils ne sont pas fonctionnels dans v0.1.0.

## Correction du 22 décembre 2026

Le statut de lecture distingue maintenant une image de système de fichiers lisible
sans table de partitions reconnue, une analyse partielle d'un disque partitionné,
une image illisible et un outil indisponible. Les sorties d'origine sont conservées,
dans la limite d'affichage existante. Les six nouveaux tests de statut utilisent
des codes de retour simulés ; ils ne constituent pas une exécution de TSK.

Résultat en environnement de développement : 10 tests réussis. La validation
d'intégration Docker Desktop et TSK sur Windows reste à effectuer.

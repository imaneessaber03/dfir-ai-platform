# Validation — initialisation (21 décembre 2026)

Tests effectués dans l'environnement Python local :
- trois tests unitaires d'intégrité, extension invalide, fichier vide ;
- parcours API : accueil, santé, import de preuve synthétique, SHA-256, persistance JSON et rejet d'extension interdite ;
- lecture syntaxique du fichier Compose avec PyYAML.

L'environnement ne possède ni Docker ni TSK. Les tests ne prouvent pas l'exécution dans
Docker, ni la validité de l'analyse forensique. Le navigateur local ne dispose pas d'un
exécutable Chromium fonctionnel : aucune capture n'a été produite.

Captures à réaliser sur Windows :
1. Arborescence projet : Visual Studio Code (explorateur).
2. Construction du conteneur : sortie de docker compose up --build -d.
3. État de santé : docker compose ps.
4. Interface : http://localhost:8000.
5. Analyse du fichier synthétique : résultat et empreinte SHA-256.

Les modules mémoire, réseau et agent IA sont réservés ; ils ne sont pas fonctionnels dans v0.1.0.

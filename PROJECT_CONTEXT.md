# Contexte du projet — DFIR Intelligence Hub

Dernière consolidation : 2026-12-22.

## Mission
Mini-projet académique défensif : concevoir et démontrer une plateforme modulaire d'investigation numérique assistée par IA, déployable localement via Docker Compose.
Le professeur recommande de commencer par le Disk Forensics, premier domaine pratiqué en TP (Autopsy et FTK Imager). Développer ensuite Memory Forensics, Network Forensics et, à terme, une corrélation inter-modules. Pour la remise du 25 décembre 2026, priorité au disque et à un véritable agent IA ; les autres modules restent des perspectives.

## Identité et exigences
- Nom retenu : DFIR Intelligence Hub (DFIR-IH).
- Dépôt privé : https://github.com/imaneessaber03/dfir-ai-platform ; branche main.
- Application web locale moderne, fonctionnelle et reproductible.
- Agent IA apportant une interprétation vérifiable des artefacts (faits, hypothèses, preuve associée, limites). Ne jamais simuler un résultat IA ou forensique.
- Livrables attendus : code, Dockerfile/Compose, tests, README, diagrammes, captures réelles, rapport LaTeX, présentation, scénario de démonstration.
- Données uniquement synthétiques ou explicitement autorisées. Ne jamais utiliser de données personnelles ni d'images disque réelles dans Git.

## Environnement déclaré par l'utilisateur
Windows AMD64, PowerShell, 16 Go de RAM. Docker Desktop 4.93.0 (240920), Docker client et engine 29.8.1, API 1.56, contexte desktop-linux, serveur Linux AMD64. Le diagnostic communiqué indique que le serveur répond. Ne pas réinstaller Docker.
La session assistant distante vérifiée est Linux et ne possède ni Docker CLI ni The Sleuth Kit. Les commandes sur Windows et captures de l'application locale doivent être exécutées via un vrai environnement Codex local ou par l'utilisateur.

## Sources et continuité
- Code et historique du dépôt, dernière base applicative : commit 83b5c89174e6e36ba0bfd87b758f5394db8e69f0.
- Historique des échanges accessibles du 21–22 décembre 2026.
- Le ZIP initial v0.1.0 (22 fichiers) est antérieur aux corrections : ne pas l'utiliser comme version de référence.
- L'espace de travail contient également deux captures Docker Desktop/Codex ; elles ne prouvent pas un lancement du projet.
- Aucun support TP ou rapport LaTeX DFIR achevé n'a été identifié dans les sources accessibles. L'historique complet de toutes les conversations et le disque Windows ne sont pas directement inspectables.

Voir [ARCHITECTURE](ARCHITECTURE.md), [PROGRESS](PROGRESS.md), [ROADMAP](ROADMAP.md), [DECISIONS](DECISIONS.md) et [AGENTS](AGENTS.md). Le [README](README.md) reste le guide d'installation, [docs/validation-initiale.md](docs/validation-initiale.md) la trace des tests initiaux.

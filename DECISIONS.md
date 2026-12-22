# Décisions techniques et justifications

État au 22 décembre 2026. Ces décisions consolident les choix accessibles ; elles ne déclarent pas les fonctionnalités futures comme réalisées.

| ID | Décision | Justification / état |
|---|---|---|
| D01 | Disk d'abord, Memory puis Network | Alignement avec les TP et demande du professeur ; validé utilisateur |
| D02 | Monolithe modulaire FastAPI | Limiter le nombre de services, conserver les modules extensibles |
| D03 | HTML/CSS/JS intégré plutôt que Streamlit | Décision prise à l'initialisation en raison du délai ; choix effectivement présent |
| D04 | TSK (mmls, fsstat, fls) | Outils en ligne de commande cohérents avec les TP Autopsy/FTK Imager ; code et Dockerfile présents, exécution à confirmer |
| D05 | SHA-256, UUID, copie mode 0400, vérification après lecture | Intégrité et traçabilité initiales des preuves ; protection complémentaire, pas de garantie d'immuabilité absolue |
| D06 | JSON et volume Docker avant SQLite | Simplifier l'infrastructure initiale, conserver les résultats ; SQLite prévu uniquement si nécessaire |
| D07 | Docker local, port localhost, utilisateur non-root, cap_drop | Reproductibilité et réduction des permissions, sans exposition du moteur ou données réelles |
| D08 | Ollama, modèle local léger | Projet initialement prévu sans API payante ; modèle précis et performance à vérifier selon 16 Go ; non implémenté |
| D09 | GitHub privé, branche main | Continuité, commits explicites, aucune donnée sensible, vérifier les modifications avant chaque publication |
| D10 | Tests unittest et TestClient | Dépendances simples et tests reproductibles ; mocks explicitement distingués des tests TSK |
| D11 | États completed, partial, failed, unavailable | Correction publiée le 22/12 ; image de système de fichiers lisible peut être complète sans table reconnue, analyse partitionnée reste partielle |
| D12 | Six documents de continuité | Demande utilisateur : réhydrater le contexte sans dupliquer README ni journal de validation |

Modifier une décision seulement avec sa date, sa raison, ses conséquences et l'autorisation utilisateur lorsqu'elle affecte le périmètre, les données ou un travail existant.

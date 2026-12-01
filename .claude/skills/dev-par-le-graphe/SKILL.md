---
name: dev-par-le-graphe
description: Obligatoire pour tout développement sur George (nouvelle fonctionnalité, refactoring, optimisation, nettoyage, toute modification de code non triviale) — partir du graphe 3D du code, donner le coût en tokens, arbitrer Opus ou Sonnet. Pas pour une correction d'une ligne ni une modification de contenu seul. À utiliser aussi pour afficher ou régénérer le graphe 3D.
---

# George : développer à partir du graphe 3D

Règle d'équipe : aucun développement non trivial ne commence sans ces trois étapes. Annonce le résultat en quelques lignes, puis attends le choix de modèle de l'utilisateur si ta recommandation diffère du modèle actuel.

## 1. Partir du graphe 3D

- Le graphe vit dans `graphify-out/` (ignoré par git, sauf `graph3d.html` qui est versionné) : `graph.json` (interrogeable), `GRAPH_REPORT.md`, `graph3d.html`.
- **Pas de graphe, ou plus ancien que le code concerné** : `graphify update .` (AST seul, gratuit, zéro token). L'extraction sémantique des docs et images (`/graphify`) coûte des tokens : seulement sur demande.
- Régénère la vue 3D depuis la racine du dépôt, puis ouvre `graphify-out/graph3d.html` :
  ```bash
  python3 .claude/skills/dev-par-le-graphe/graph3d.py
  ```
  Le script affiche aussi les points centraux (symboles les plus reliés).
- Avant tout `grep` ou lecture de source : `graphify query "<question>"`, `graphify path "A" "B"`, `graphify explain "<symbole>"`. Note les communautés touchées et les points centraux traversés (ex. `ingestion/models.py`, `api/schemas.py`, `engine/patterns/__init__.py`, `PatternMatch`, `Decision`, `get_engine()`).
- Optimiser = réutiliser ce qui existe, supprimer doublons et code mort que le graphe montre, ne pas alourdir un point central quand un endroit plus étroit convient.
- Après la modification : `graphify update .`, et régénère `graph3d.html` si le changement est structurel (puis commite-le).

## 2. Donner le coût en tokens

- **Avant** : ordre de grandeur (entrée + sortie) et ce qui le fait monter (fichiers à lire, sous-agents, relectures `/code-review`, `/security-review`).
- **Après** : le chiffre réel si la session peut le lire, sinon dis que c'est une estimation.

## 3. Arbitrer Opus ou Sonnet

Recommande un modèle avec une ligne de justification. L'utilisateur décide : ne change jamais de modèle toi-même.

- **Sonnet** : changement limité à une communauté, contenu, documentation, nettoyage mécanique, config et build, composant web isolé. Défaut quand l'impact du graphe est étroit.
- **Opus** : changement qui traverse plusieurs communautés ou touche un point central, refactoring, schéma de base, `api/auth.py`, calculs financiers (`engine/exit_levels.py`, `engine/propose_decisions.py`, `api/routers/portfolios.py`), relectures de sécurité ou d'accessibilité.

Opus coûte plusieurs fois plus cher par token que Sonnet : dis-le qualitativement, sans citer de prix.

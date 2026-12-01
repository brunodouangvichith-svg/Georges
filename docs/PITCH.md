# George : pitch d'ascenseur

> **George transforme le bruit des marchés en décisions lisibles, justifiées et laissées à votre jugement.**

## Le problème

Surveiller une centaine de valeurs chaque jour demande du temps et des outils que peu d'investisseurs ont. Les signaux utiles se noient dans le bruit.

## Ce que fait George

Chaque jour, George analyse les **102 valeurs du CAC 40 et du CAC Mid 60** et détecte près de 50 figures chartistes (cassures, doubles creux, croisements dorés, divergences RSI, bougies japonaises, MACD, Bollinger…). Chaque figure reçoit un **score de confiance appris** (modèle XGBoost entraîné sur des backtests), et chaque panier de valeurs un **George Index**.

## Ce qui le distingue

- **Un cycle de décision complet :** George propose, calcule les niveaux d'entrée et de sortie, puis suit la position jusqu'à sa clôture. L'utilisateur confirme chaque étape.
- **Deux voix qui s'expliquent :** George rédige l'argumentaire de chaque décision. Jane donne un second avis nourri de théorie de portefeuille et de la méthode Fujimoto. Les chiffres sont calculés en Python, et le LLM n'a pas le droit de citer ce qui ne lui a pas été fourni.
- **Un chat ouvert :** on peut l'interroger sur n'importe quelle société, même hors de l'univers suivi, avec analyse technique en direct et recherche web.
- **Une veille continue :** actualités des entreprises, contexte géopolitique et macroéconomique, puis un rapport stratégique hebdomadaire envoyé par email.
- **Des portefeuilles nommés,** persistés en base, pour suivre ses propres paniers.

## Le garde-fou

George **propose, il n'exécute jamais**. Aucun ordre n'est envoyé à un courtier, aucun modèle n'est promu sans validation humaine, et aucune décision n'est clôturée automatiquement.

## Sous le capot

FastAPI, React, Supabase (Postgres et authentification), Mistral avec DeepSeek en secours, hébergé sur Render. L'appli mobile Flutter est en pause (nov. 2026).

## En une phrase

George fait le travail de surveillance et d'analyse à votre place, vous gardez la décision.

---

*Sources : `CLAUDE.md`, `README.md`, `docs/claude/overview.md`. « Près de 50 figures » est une estimation tirée de la doc (13 détecteurs d'origine, 35 ajoutés, plus quelques indicateurs) : à vérifier dans `engine/patterns/__init__.py:DETECTORS` avant toute publication.*

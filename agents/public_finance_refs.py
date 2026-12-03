"""Références de finances publiques 2025-2026 (France) fournies par l'utilisateur,
injectées comme sources numérotées dans le rapport stratégique, avec leur
niveau de fiabilité : le LLM doit distinguer l'officiel du non officiel.

shortcut: valeurs saisies à la main (`SAISI_LE`), à rafraîchir quand l'Insee
ou la loi de finances publie de nouveaux chiffres ; pas de collecte automatique.
Au-delà de `MAX_AGE_DAYS`, `current_references` les signale comme peut-être périmées."""

import datetime

SAISI_LE = datetime.date(2026, 12, 3)
MAX_AGE_DAYS = 180

OFFICIELLE = "source officielle"
NON_OFFICIELLE = "source non officielle, à vérifier"
ESTIMATION = "estimation, pas un chiffre publié"

REFERENCES = [
    {
        "theme": "Dépenses publiques 2026",
        "titre": "budget.gouv.fr — budget de l'État (exécution à fin octobre)",
        "url": "https://www.budget.gouv.fr/budget-etat",
        "fiabilite": OFFICIELLE,
        "extrait": "Source officielle du ministère pour l'exécution du budget de l'État à fin octobre 2026.",
    },
    {
        "theme": "Dépenses publiques 2026",
        "titre": "budget-france.fr — budget de l'État",
        "url": "https://budget-france.fr/",
        "fiabilite": NON_OFFICIELLE,
        "extrait": "Budget de l'État : 526 milliards d'euros.",
    },
    {
        "theme": "Dépenses publiques 2026",
        "titre": "argent-public.info — dépenses 2026",
        "url": "https://argent-public.info/depenses-2026/",
        "fiabilite": NON_OFFICIELLE,
        "extrait": (
            "Dépenses publiques (État, Sécurité sociale, collectivités) : 1 722 milliards d'euros en 2026, "
            "selon la loi de finances initiale et la loi de financement de la Sécurité sociale."
        ),
    },
    {
        "theme": "Dépenses publiques 2026",
        "titre": "dettedelafrance.fr — budget de la France",
        "url": "https://dettedelafrance.fr/budget-de-la-france",
        "fiabilite": NON_OFFICIELLE,
        "extrait": (
            "Autre estimation : 1 600 milliards d'euros de dépenses publiques, 1 450 milliards de recettes, "
            "152,5 milliards de déficit, soit 5,1 % du PIB. Écart avec les 1 722 milliards ci-dessus non expliqué : "
            "les deux totaux restent à vérifier."
        ),
    },
    {
        "theme": "Prélèvements obligatoires",
        "titre": "Insee — prélèvements obligatoires 2025",
        "url": "https://www.insee.fr/fr/statistiques/2381412",
        "fiabilite": OFFICIELLE,
        "extrait": "Taux de prélèvements obligatoires de 43,6 % du PIB en 2025.",
    },
    {
        "theme": "Prélèvements obligatoires",
        "titre": "Rexecode — bilan des prélèvements obligatoires 2026",
        "url": "https://www.rexecode.fr/competitivite-croissance/documents-de-travail/bilan-des-prelevements-obligatoires-2026-le-choc-fiscal-s-installe-en-france",
        "fiabilite": "estimation d'un institut privé",
        "extrait": (
            "Estimation 2026 : taux de prélèvements obligatoires de 44,1 % du PIB, contre 41,4 % avant le choc "
            "fiscal du début des années 2010."
        ),
    },
    {
        "theme": "Prélèvements obligatoires",
        "titre": "OFCE — budget 2026",
        "url": "https://ofce.github.io/budget2026/",
        "fiabilite": "prévision d'un institut",
        "extrait": "Prévision : les prélèvements obligatoires augmenteront de 0,3 point de PIB en 2026, leur composition évoluant.",
    },
    {
        "theme": "Prélèvements obligatoires",
        "titre": "Calcul de George (ordre de grandeur)",
        "url": "https://www.insee.fr/fr/statistiques/2381412",
        "fiabilite": ESTIMATION,
        "extrait": (
            "En montant, les prélèvements obligatoires représentent environ 1 300 milliards d'euros : calcul "
            "personnel sur un PIB d'environ 3 000 milliards, aucune source ne donne ce montant."
        ),
    },
]


def current_references(today: datetime.date | None = None) -> list[dict]:
    """Copie des références ; si la saisie est trop ancienne, chaque `fiabilite`
    le dit (le LLM doit alors le signaler au lecteur)."""
    today = today or datetime.date.today()
    stale = (today - SAISI_LE).days > MAX_AGE_DAYS
    note = f" · saisi le {SAISI_LE.isoformat()}, peut-être périmé" if stale else ""
    return [{**ref, "fiabilite": ref["fiabilite"] + note} for ref in REFERENCES]

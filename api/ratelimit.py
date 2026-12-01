"""Limitation de débit des routes coûteuses (appels LLM, envoi d'e-mail).

Ces routes consomment des API payantes ou à quota (Mistral/DeepSeek/Tavily,
Resend) : sans plafond, un client en boucle (ou un jeton volé) vide le quota
du mois. Fenêtre glissante par utilisateur (id Supabase) et par route.

shortcut: compteurs en mémoire du processus — valable tant que `george-api`
tourne en un seul worker (plan gratuit Render) ; passer à Redis (déjà
provisionné dans infra/) si l'API passe à plusieurs workers.
"""

import time
from collections import defaultdict, deque

from fastapi import Depends, HTTPException

from api.auth import require_user

_hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def rate_limit(name: str, max_calls: int, window_seconds: int):
    """Dépendance FastAPI : au plus `max_calls` appels par `window_seconds`
    pour un utilisateur donné, sinon 429 avec `Retry-After`."""

    def dependency(user_id: str = Depends(require_user)) -> None:
        now = time.monotonic()
        hits = _hits[(name, user_id)]
        while hits and now - hits[0] >= window_seconds:
            hits.popleft()
        if len(hits) >= max_calls:
            retry_after = max(1, int(window_seconds - (now - hits[0])) + 1)
            raise HTTPException(
                status_code=429,
                detail=f"Trop de requêtes sur cette fonction : réessaie dans {retry_after} s.",
                headers={"Retry-After": str(retry_after)},
            )
        hits.append(now)

    return dependency


def reset() -> None:
    """Vide les compteurs (tests)."""
    _hits.clear()

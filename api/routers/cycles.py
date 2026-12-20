"""Endpoint `/cycles/benner` — position de l'année en cours dans le cycle de
Benner (`engine/benner_cycle.py`). Calcul pur, ni base ni service externe."""

import datetime

from fastapi import APIRouter

from engine.benner_cycle import benner_status

router = APIRouter(prefix="/cycles", tags=["cycles"])


@router.get("/benner")
def get_benner_cycle():
    return benner_status(datetime.date.today().year)

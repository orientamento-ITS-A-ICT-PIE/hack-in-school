"""
Registro automatico delle sfide del catalogo S01..S25.
Scopre tutti i moduli `sNN_*.py` presenti nel package e completa gli slot
mancanti con `crea_sfida_segnaposto`.
"""
from __future__ import annotations

import importlib
import pkgutil
import re

from ..modello import Sfida
from .base import costruisci_sfida
from .segnaposto import crea_sfida_segnaposto

_RE_MODULO_SFIDA = re.compile(r"^s(\d{2})_[a-z0-9_]+$")


def carica_catalogo(seed: str | int, n_varianti: int = 25) -> list[Sfida]:
    """Carica le 25 sfide ordinate per `sfida_id` (S01..S25)."""
    sfide_reali: dict[str, Sfida] = {}

    for info in pkgutil.iter_modules(__path__):
        if _RE_MODULO_SFIDA.match(info.name):
            modulo = importlib.import_module(f"{__name__}.{info.name}")
            if not hasattr(modulo, "SFIDA"):
                raise AttributeError(f"Il modulo {info.name} non espone l'oggetto `SFIDA`.")
            gen = modulo.SFIDA
            sfida = costruisci_sfida(gen, seed=seed, n=n_varianti)
            if sfida.sfida_id in sfide_reali:
                raise ValueError(f"ID sfida duplicato nel package: {sfida.sfida_id}")
            sfide_reali[sfida.sfida_id] = sfida

    catalogo: list[Sfida] = []
    for idx in range(1, 26):
        sid = f"S{idx:02d}"
        if sid in sfide_reali:
            catalogo.append(sfide_reali[sid])
        else:
            catalogo.append(crea_sfida_segnaposto(sid, seed=seed, n=n_varianti))

    return catalogo
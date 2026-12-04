"""
Protocollo base e helper per la definizione delle sfide (S01..S25).
"""
from __future__ import annotations

import random
from typing import Protocol

from ..modello import Sfida, Variante


class GeneratoreSfida(Protocol):
    """Interfaccia che ogni modulo `sNN_*.py` deve esporre tramite `SFIDA`."""
    sfida_id: str
    fase: int
    indice_fase: int
    titolo: str
    tipo: str
    punti_base: int
    bonus: tuple[int, int, int]
    costi_aiuto: tuple[int, int, int]
    aiuti: tuple[str, str, str]
    segnaposto: bool
    eccezione_anti_fuga: bool
    motivo_eccezione: str

    def genera(self, rng: random.Random, n: int = 25) -> list[Variante]:
        ...


def costruisci_sfida(gen: GeneratoreSfida, seed: str | int, n: int = 25) -> Sfida:
    """Esegue il generatore della sfida con il suo sub-RNG isolato e restituisce `Sfida`."""
    sub_rng = random.Random(f"{seed}-gen-{gen.sfida_id}")
    varianti = tuple(gen.genera(sub_rng, n=n))
    return Sfida(
        sfida_id=gen.sfida_id,
        fase=gen.fase,
        indice_fase=gen.indice_fase,
        titolo=gen.titolo,
        tipo=gen.tipo,
        punti_base=gen.punti_base,
        bonus=gen.bonus,
        costi_aiuto=gen.costi_aiuto,
        aiuti=gen.aiuti,
        segnaposto=getattr(gen, "segnaposto", False),
        eccezione_anti_fuga=getattr(gen, "eccezione_anti_fuga", False),
        motivo_eccezione=getattr(gen, "motivo_eccezione", ""),
        varianti=varianti,
    )
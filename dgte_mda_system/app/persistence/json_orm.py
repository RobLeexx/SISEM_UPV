"""
Capa de Persistencia: Mapeo ORM hacia JSON con validación de esquema,
escritura atómica segura y verificación de integridad global.
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from app.domain.entities import Aeronave, NaveNodriza, Pasajero, Revision
from app.domain.exceptions import IntegrityConstraintError


@dataclass
class ORMCollectionMapping:
    """Configuración de mapeo ORM entre una entidad de dominio y su colección JSON."""

    entity_cls: type
    json_key: str
    pk_field: str


ORM_MAPPINGS: Dict[str, ORMCollectionMapping] = {
    "naves_nodriza": ORMCollectionMapping(
        entity_cls=NaveNodriza,
        json_key="naves_nodriza",
        pk_field="idNaveNodriza",
    ),
    "aeronaves": ORMCollectionMapping(
        entity_cls=Aeronave,
        json_key="aeronaves",
        pk_field="idAeronave",
    ),
    "pasajeros": ORMCollectionMapping(
        entity_cls=Pasajero,
        json_key="pasajeros",
        pk_field="idPasajero",
    ),
    "revisiones": ORMCollectionMapping(
        entity_cls=Revision,
        json_key="revisiones",
        pk_field="idRevision",
    ),
}


class JsonORMRepository:
    """Repositorio ORM basado en archivo JSON con integridad referencial y de unicidad."""

    def __init__(self, db_path: str | Path = "data/dgte_state.json") -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        if not self._db_path.exists():
            self._save_raw(
                {
                    "naves_nodriza": [],
                    "aeronaves": [],
                    "pasajeros": [],
                    "revisiones": [],
                }
            )

    @property
    def db_path(self) -> Path:
        return self._db_path

    def _save_raw(self, payload: dict) -> None:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            dir=str(self._db_path.parent), prefix=".tmp_dgte_", suffix=".json"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
                json.dump(payload, tmp_file, indent=2, ensure_ascii=False)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())
            os.replace(tmp_path, self._db_path)
        except Exception:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise

    def load_all(
        self,
    ) -> tuple[Dict[str, NaveNodriza], Dict[str, Aeronave], Dict[str, Pasajero], List[Revision]]:
        with self._db_path.open("r", encoding="utf-8") as f:
            raw = json.load(f)

        naves: Dict[str, NaveNodriza] = {}
        for item in raw.get(ORM_MAPPINGS["naves_nodriza"].json_key, []):
            nave = NaveNodriza.from_dict(item)
            if nave.idNaveNodriza in naves:
                raise IntegrityConstraintError(
                    "El identificador de la nave nodriza debe ser único en el sistema."
                )
            naves[nave.idNaveNodriza] = nave

        aeronaves: Dict[str, Aeronave] = {}
        for item in raw.get(ORM_MAPPINGS["aeronaves"].json_key, []):
            aero = Aeronave.from_dict(item)
            if aero.idAeronave in aeronaves:
                raise IntegrityConstraintError(
                    f"El identificador de la aeronave '{aero.idAeronave}' debe ser único."
                )
            aeronaves[aero.idAeronave] = aero

        pasajeros: Dict[str, Pasajero] = {}
        for item in raw.get(ORM_MAPPINGS["pasajeros"].json_key, []):
            pax = Pasajero.from_dict(item)
            if pax.idPasajero in pasajeros:
                raise IntegrityConstraintError(
                    "El identificador del pasajero debe ser único."
                )
            pasajeros[pax.idPasajero] = pax

        revisiones: List[Revision] = []
        seen_rev_ids = set()
        seen_daily_keys = set()
        for item in raw.get(ORM_MAPPINGS["revisiones"].json_key, []):
            rev = Revision.from_dict(item)
            if rev.idRevision in seen_rev_ids:
                raise IntegrityConstraintError(
                    f"El identificador de revisión '{rev.idRevision}' debe ser único."
                )
            daily_key = (rev.idAeronaveRevisada, rev.fecha.isoformat())
            if daily_key in seen_daily_keys:
                raise IntegrityConstraintError(
                    "Solo puede realizarse una revisión por día en cada aeronave."
                )
            seen_rev_ids.add(rev.idRevision)
            seen_daily_keys.add(daily_key)
            revisiones.append(rev)

        return naves, aeronaves, pasajeros, revisiones

    def save_all(
        self,
        naves: Dict[str, NaveNodriza],
        aeronaves: Dict[str, Aeronave],
        pasajeros: Dict[str, Pasajero],
        revisiones: List[Revision],
    ) -> None:
        # Validar reglas globales antes de persistir
        self._assert_global_integrity(naves, aeronaves, pasajeros, revisiones)

        payload = {
            ORM_MAPPINGS["naves_nodriza"].json_key: [
                n.to_dict() for n in naves.values()
            ],
            ORM_MAPPINGS["aeronaves"].json_key: [
                a.to_dict() for a in aeronaves.values()
            ],
            ORM_MAPPINGS["pasajeros"].json_key: [
                p.to_dict() for p in pasajeros.values()
            ],
            ORM_MAPPINGS["revisiones"].json_key: [
                r.to_dict() for r in revisiones
            ],
        }
        self._save_raw(payload)

    def _assert_global_integrity(
        self,
        naves: Dict[str, NaveNodriza],
        aeronaves: Dict[str, Aeronave],
        pasajeros: Dict[str, Pasajero],
        revisiones: List[Revision],
    ) -> None:
        # 1. Unicidad de idNaveNodriza
        if len(naves) != len({n.idNaveNodriza for n in naves.values()}):
            raise IntegrityConstraintError(
                "El identificador de la nave nodriza debe ser único en el sistema."
            )

        # 2. Capacidad máxima y relaciones 1..N con NaveNodriza (origen/destino)
        for aero in aeronaves.values():
            if not (0 <= aero.numPasajerosActuales <= aero.maxMarcianos):
                raise IntegrityConstraintError(
                    "El número de pasajeros a bordo no puede superar el máximo de marcianos permitido ni ser negativo."
                )
            if aero.idNaveNodrizaOrigen not in naves:
                raise IntegrityConstraintError(
                    f"La nave nodriza de origen '{aero.idNaveNodrizaOrigen}' no existe."
                )
            if aero.idNaveNodrizaDestino not in naves:
                raise IntegrityConstraintError(
                    f"La nave nodriza de destino '{aero.idNaveNodrizaDestino}' no existe."
                )

        # 3. Coherencia de pasajeros a bordo y conteo exacto en cada aeronave
        boarded_count_by_aero: Dict[str, int] = {aid: 0 for aid in aeronaves}
        for pax in pasajeros.values():
            coherente = (pax.aBordo and pax.idAeronaveActual is not None) or (
                (not pax.aBordo) and pax.idAeronaveActual is None
            )
            if not coherente:
                raise IntegrityConstraintError(
                    "Un pasajero a bordo debe tener una aeronave asignada y viceversa."
                )
            if pax.aBordo and pax.idAeronaveActual is not None:
                if pax.idAeronaveActual not in aeronaves:
                    raise IntegrityConstraintError(
                        f"El pasajero '{pax.idPasajero}' referencia a una aeronave inexistente '{pax.idAeronaveActual}'."
                    )
                boarded_count_by_aero[pax.idAeronaveActual] += 1

        for aid, aero in aeronaves.items():
            if aero.numPasajerosActuales != boarded_count_by_aero.get(aid, 0):
                raise IntegrityConstraintError(
                    "El número de pasajeros a bordo no puede superar el máximo de marcianos permitido ni ser negativo."
                )

        # 4. Máximo una revisión diaria por aeronave e integridad referencial
        daily_set = set()
        for rev in revisiones:
            if rev.idAeronaveRevisada not in aeronaves:
                raise IntegrityConstraintError(
                    f"La aeronave revisada '{rev.idAeronaveRevisada}' no existe."
                )
            key = (rev.idAeronaveRevisada, rev.fecha.isoformat())
            if key in daily_set:
                raise IntegrityConstraintError(
                    "Solo puede realizarse una revisión por día en cada aeronave."
                )
            daily_set.add(key)

    def reset_database(self) -> None:
        self._save_raw(
            {
                "naves_nodriza": [],
                "aeronaves": [],
                "pasajeros": [],
                "revisiones": [],
            }
        )

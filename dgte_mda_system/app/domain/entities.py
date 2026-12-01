"""
Entidades de Dominio y Objetos de Valor del Modelo de Objetos OO-Method.
Los atributos variables mutan exclusivamente mediante eventos explícitos del Modelo Funcional.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional, Tuple

from app.domain.exceptions import (
    IntegrityConstraintError,
    PreconditionError,
)
from app.domain.state_machines import (
    AERONAVE_ALLOWED_EVENTS,
    NAVE_NODRIZA_ALLOWED_EVENTS,
    PASAJERO_ALLOWED_EVENTS,
    REVISION_ALLOWED_EVENTS,
    EstadoAeronave,
    EstadoNaveNodriza,
    EstadoPasajero,
    EstadoRevision,
    assert_transition_allowed,
    compute_next_aeronave_state,
)


@dataclass(frozen=True)
class AgenteDGTE:
    """Objeto de Valor que representa al agente autorizado del Modelo de Agentes."""

    nombre: str
    rol: str = "EmpleadoDGTE"

    def __post_init__(self) -> None:
        if not self.nombre or not self.nombre.strip():
            raise IntegrityConstraintError(
                "El nombre del agente DGTE (Trabajador DGTE / Revisor DGTE) es obligatorio."
            )


class NaveNodriza:
    """Entidad de dominio: NaveNodriza."""

    def __init__(
        self,
        id_nave_nodriza: str,
        nombre_nave_nodriza: str,
        estado: EstadoNaveNodriza = EstadoNaveNodriza.ACTIVA,
    ) -> None:
        if not id_nave_nodriza or not id_nave_nodriza.strip():
            raise IntegrityConstraintError(
                "El identificador de la nave nodriza es obligatorio."
            )
        if not nombre_nave_nodriza or not nombre_nave_nodriza.strip():
            raise IntegrityConstraintError(
                "El nombre de la nave nodriza no puede estar vacío."
            )
        self._id_nave_nodriza: str = id_nave_nodriza.strip()
        self._nombre_nave_nodriza: str = nombre_nave_nodriza.strip()
        self._estado: EstadoNaveNodriza = estado

    @property
    def idNaveNodriza(self) -> str:
        return self._id_nave_nodriza

    @property
    def nombreNaveNodriza(self) -> str:
        return self._nombre_nave_nodriza

    @property
    def estado(self) -> EstadoNaveNodriza:
        return self._estado

    def modificarNombreNaveNodriza(self, p_nuevoNombre: str) -> None:
        """
        Evento propio: modifica nombreNaveNodriza si p_nuevoNombre <> "".
        Valida transición DTE y evaluación funcional.
        """
        assert_transition_allowed(
            entity_name="NaveNodriza",
            current_state=self._estado,
            event_name="modificarNombreNaveNodriza",
            allowed_map=NAVE_NODRIZA_ALLOWED_EVENTS,
        )
        if p_nuevoNombre is None or p_nuevoNombre == "" or not p_nuevoNombre.strip():
            raise PreconditionError(
                "El nuevo nombre de la nave nodriza no puede estar vacío (p_nuevoNombre <> '')."
            )
        self._nombre_nave_nodriza = p_nuevoNombre.strip()
        self._validar_integridad()

    def _validar_integridad(self) -> None:
        if not self._id_nave_nodriza or not self._nombre_nave_nodriza:
            raise IntegrityConstraintError(
                "El identificador de la nave nodriza debe ser único en el sistema."
            )

    def to_dict(self) -> dict:
        return {
            "idNaveNodriza": self._id_nave_nodriza,
            "nombreNaveNodriza": self._nombre_nave_nodriza,
            "estado": self._estado.value,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "NaveNodriza":
        return cls(
            id_nave_nodriza=data["idNaveNodriza"],
            nombre_nave_nodriza=data["nombreNaveNodriza"],
            estado=EstadoNaveNodriza(data.get("estado", EstadoNaveNodriza.ACTIVA.value)),
        )


class Aeronave:
    """Entidad de dominio: Aeronave."""

    def __init__(
        self,
        id_aeronave: str,
        nombre_aeronave: str,
        max_marcianos: int,
        id_nave_nodriza_origen: str,
        id_nave_nodriza_destino: str,
        num_pasajeros_actuales: int = 0,
        estado: Optional[EstadoAeronave] = None,
    ) -> None:
        if not id_aeronave or not id_aeronave.strip():
            raise IntegrityConstraintError("El identificador de la aeronave es obligatorio.")
        if not nombre_aeronave or not nombre_aeronave.strip():
            raise IntegrityConstraintError("El nombre de la aeronave es obligatorio.")
        if not isinstance(max_marcianos, int) or isinstance(max_marcianos, bool) or max_marcianos <= 0:
            raise IntegrityConstraintError(
                "El número de pasajeros a bordo no puede superar el máximo de marcianos permitido ni ser negativo."
            )
        if not id_nave_nodriza_origen or not id_nave_nodriza_origen.strip():
            raise IntegrityConstraintError("La nave nodriza de origen es obligatoria.")
        if not id_nave_nodriza_destino or not id_nave_nodriza_destino.strip():
            raise IntegrityConstraintError("La nave nodriza de destino es obligatoria.")
        if num_pasajeros_actuales < 0 or num_pasajeros_actuales > max_marcianos:
            raise IntegrityConstraintError(
                "El número de pasajeros a bordo no puede superar el máximo de marcianos permitido ni ser negativo."
            )

        self._id_aeronave: str = id_aeronave.strip()
        self._nombre_aeronave: str = nombre_aeronave.strip()
        self._max_marcianos: int = max_marcianos
        self._id_nave_nodriza_origen: str = id_nave_nodriza_origen.strip()
        self._id_nave_nodriza_destino: str = id_nave_nodriza_destino.strip()
        self._num_pasajeros_actuales: int = num_pasajeros_actuales
        self._estado: EstadoAeronave = (
            estado
            if estado is not None
            else compute_next_aeronave_state(num_pasajeros_actuales, max_marcianos)
        )
        self._validar_integridad()

    @property
    def idAeronave(self) -> str:
        return self._id_aeronave

    @property
    def nombreAeronave(self) -> str:
        return self._nombre_aeronave

    @property
    def maxMarcianos(self) -> int:
        return self._max_marcianos

    @property
    def idNaveNodrizaOrigen(self) -> str:
        return self._id_nave_nodriza_origen

    @property
    def idNaveNodrizaDestino(self) -> str:
        return self._id_nave_nodriza_destino

    @property
    def numPasajerosActuales(self) -> int:
        return self._num_pasajeros_actuales

    @property
    def plazasDisponibles(self) -> int:
        """Atributo derivado: maxMarcianos - numPasajerosActuales."""
        return self._max_marcianos - self._num_pasajeros_actuales

    @property
    def esRutaCircular(self) -> bool:
        """Atributo derivado: idNaveNodrizaOrigen = idNaveNodrizaDestino."""
        return self._id_nave_nodriza_origen == self._id_nave_nodriza_destino

    @property
    def estado(self) -> EstadoAeronave:
        return self._estado

    def asignarPasajeroAeronave(self, p_idPasajero: str, p_idAeronave: str) -> None:
        """
        Evento compartido con Pasajero.
        Condición funcional: numPasajerosActuales < maxMarcianos -> numPasajerosActuales + 1.
        """
        assert_transition_allowed(
            entity_name="Aeronave",
            current_state=self._estado,
            event_name="asignarPasajeroAeronave",
            allowed_map=AERONAVE_ALLOWED_EVENTS,
        )
        if p_idAeronave != self._id_aeronave:
            raise PreconditionError(
                f"La aeronave '{p_idAeronave}' no coincide con la aeronave '{self._id_aeronave}'."
            )
        if not (self._num_pasajeros_actuales < self._max_marcianos):
            raise PreconditionError(
                "No pueden subir más pasajeros: la aeronave ha alcanzado su capacidad máxima permitida."
            )

        self._num_pasajeros_actuales = self._num_pasajeros_actuales + 1
        self._estado = compute_next_aeronave_state(
            self._num_pasajeros_actuales, self._max_marcianos
        )
        self._validar_integridad()

    def bajarPasajeroAeronave(
        self,
        p_idPasajero: str,
        p_idAeronave: str,
        pasajero_esta_a_bordo: bool,
    ) -> None:
        """
        Evento compartido con Pasajero.
        Precondición: numPasajerosActuales > 0 AND pasajeroEstaABordo(p_idPasajero, p_idAeronave).
        Efecto funcional: numPasajerosActuales - 1.
        """
        assert_transition_allowed(
            entity_name="Aeronave",
            current_state=self._estado,
            event_name="bajarPasajeroAeronave",
            allowed_map=AERONAVE_ALLOWED_EVENTS,
        )
        if p_idAeronave != self._id_aeronave:
            raise PreconditionError(
                "El pasajero no se encuentra actualmente a bordo de la aeronave indicada."
            )
        if not (self._num_pasajeros_actuales > 0 and pasajero_esta_a_bordo):
            raise PreconditionError(
                "El pasajero no se encuentra actualmente a bordo de la aeronave indicada."
            )

        self._num_pasajeros_actuales = self._num_pasajeros_actuales - 1
        self._estado = compute_next_aeronave_state(
            self._num_pasajeros_actuales, self._max_marcianos
        )
        self._validar_integridad()

    def registrarRevisionAeronave(
        self,
        p_idRevision: str,
        p_nombreRevisor: str,
        p_idAeronave: str,
        p_fecha: date,
        marcianos_a_bordo: List[str],
    ) -> "Revision":
        """
        Evento compartido con Revision.
        Mantiene el estado actual de ocupación de la aeronave y genera una instancia de Revision.
        """
        assert_transition_allowed(
            entity_name="Aeronave",
            current_state=self._estado,
            event_name="registrarRevisionAeronave",
            allowed_map=AERONAVE_ALLOWED_EVENTS,
        )
        if p_idAeronave != self._id_aeronave:
            raise PreconditionError(
                "El identificador de aeronave no coincide con la aeronave seleccionada."
            )
        revision = Revision(
            id_revision=p_idRevision,
            nombre_revisor=p_nombreRevisor,
            id_aeronave_revisada=self._id_aeronave,
            fecha=p_fecha,
            lista_marcianos_a_bordo=list(marcianos_a_bordo),
        )
        self._estado = compute_next_aeronave_state(
            self._num_pasajeros_actuales, self._max_marcianos
        )
        self._validar_integridad()
        return revision

    def _validar_integridad(self) -> None:
        if not (0 <= self._num_pasajeros_actuales <= self._max_marcianos):
            raise IntegrityConstraintError(
                "El número de pasajeros a bordo no puede superar el máximo de marcianos permitido ni ser negativo."
            )

    def to_dict(self) -> dict:
        return {
            "idAeronave": self._id_aeronave,
            "nombreAeronave": self._nombre_aeronave,
            "maxMarcianos": self._max_marcianos,
            "idNaveNodrizaOrigen": self._id_nave_nodriza_origen,
            "idNaveNodrizaDestino": self._id_nave_nodriza_destino,
            "numPasajerosActuales": self._num_pasajeros_actuales,
            "plazasDisponibles": self.plazasDisponibles,
            "esRutaCircular": self.esRutaCircular,
            "estado": self._estado.value,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Aeronave":
        return cls(
            id_aeronave=data["idAeronave"],
            nombre_aeronave=data["nombreAeronave"],
            max_marcianos=int(data["maxMarcianos"]),
            id_nave_nodriza_origen=data["idNaveNodrizaOrigen"],
            id_nave_nodriza_destino=data["idNaveNodrizaDestino"],
            num_pasajeros_actuales=int(data.get("numPasajerosActuales", 0)),
            estado=EstadoAeronave(data["estado"]) if "estado" in data else None,
        )


class Pasajero:
    """Entidad de dominio: Pasajero."""

    def __init__(
        self,
        id_pasajero: str,
        nombre_pasajero: str,
        id_aeronave_actual: Optional[str] = None,
        a_bordo: bool = False,
        estado: Optional[EstadoPasajero] = None,
    ) -> None:
        if not id_pasajero or not id_pasajero.strip():
            raise IntegrityConstraintError("El identificador del pasajero es obligatorio.")
        if not nombre_pasajero or not nombre_pasajero.strip():
            raise IntegrityConstraintError("El nombre del pasajero es obligatorio.")

        self._id_pasajero: str = id_pasajero.strip()
        self._nombre_pasajero: str = nombre_pasajero.strip()
        self._a_bordo: bool = bool(a_bordo)
        self._id_aeronave_actual: Optional[str] = (
            id_aeronave_actual.strip() if id_aeronave_actual else None
        )
        self._estado: EstadoPasajero = (
            estado
            if estado is not None
            else (
                EstadoPasajero.EN_VUELO
                if self._a_bordo
                else EstadoPasajero.REGISTRADO_EN_TIERRA
            )
        )
        self._validar_integridad()

    @property
    def idPasajero(self) -> str:
        return self._id_pasajero

    @property
    def nombrePasajero(self) -> str:
        return self._nombre_pasajero

    @property
    def idAeronaveActual(self) -> Optional[str]:
        return self._id_aeronave_actual

    @property
    def aBordo(self) -> bool:
        return self._a_bordo

    @property
    def estado(self) -> EstadoPasajero:
        return self._estado

    def asignarPasajeroAeronave(self, p_idPasajero: str, p_idAeronave: str) -> None:
        """
        Evento compartido con Aeronave.
        Condición: NOT aBordo -> aBordo = verdadero, idAeronaveActual = p_idAeronave, estado = EnVuelo.
        """
        assert_transition_allowed(
            entity_name="Pasajero",
            current_state=self._estado,
            event_name="asignarPasajeroAeronave",
            allowed_map=PASAJERO_ALLOWED_EVENTS,
        )
        if p_idPasajero != self._id_pasajero:
            raise PreconditionError(
                "El identificador del pasajero no coincide con el pasajero seleccionado."
            )
        if self._a_bordo:
            raise PreconditionError(
                "El pasajero debe estar dado de alta y no encontrarse ya asignado a una aeronave."
            )
        if not p_idAeronave or not p_idAeronave.strip():
            raise PreconditionError("Debe indicarse una aeronave válida.")

        self._a_bordo = True
        self._id_aeronave_actual = p_idAeronave.strip()
        self._estado = EstadoPasajero.EN_VUELO
        self._validar_integridad()

    def bajarPasajeroAeronave(self, p_idPasajero: str, p_idAeronave: str) -> None:
        """
        Evento compartido con Aeronave.
        Condición: aBordo AND idAeronaveActual = p_idAeronave -> aBordo = falso, idAeronaveActual = nulo.
        """
        assert_transition_allowed(
            entity_name="Pasajero",
            current_state=self._estado,
            event_name="bajarPasajeroAeronave",
            allowed_map=PASAJERO_ALLOWED_EVENTS,
        )
        if p_idPasajero != self._id_pasajero:
            raise PreconditionError(
                "El identificador del pasajero no coincide con el pasajero seleccionado."
            )
        if not (self._a_bordo and self._id_aeronave_actual == p_idAeronave):
            raise PreconditionError("El pasajero no está subido en la aeronave indicada.")

        self._a_bordo = False
        self._id_aeronave_actual = None
        self._estado = EstadoPasajero.REGISTRADO_EN_TIERRA
        self._validar_integridad()

    def _validar_integridad(self) -> None:
        # Coherencia entre estado a bordo y aeronave asignada: aBordo <=> idAeronaveActual is not None
        coherente = (self._a_bordo and self._id_aeronave_actual is not None) or (
            (not self._a_bordo) and self._id_aeronave_actual is None
        )
        if not coherente:
            raise IntegrityConstraintError(
                "Un pasajero a bordo debe tener una aeronave asignada y viceversa."
            )

    def to_dict(self) -> dict:
        return {
            "idPasajero": self._id_pasajero,
            "nombrePasajero": self._nombre_pasajero,
            "idAeronaveActual": self._id_aeronave_actual,
            "aBordo": self._a_bordo,
            "estado": self._estado.value,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Pasajero":
        return cls(
            id_pasajero=data["idPasajero"],
            nombre_pasajero=data["nombrePasajero"],
            id_aeronave_actual=data.get("idAeronaveActual"),
            a_bordo=bool(data.get("aBordo", False)),
            estado=EstadoPasajero(data["estado"]) if "estado" in data else None,
        )


class Revision:
    """
    Entidad de dominio histórica e inmutable: Revision.
    Una vez creada, sus atributos permanecen inmutables.
    """

    def __init__(
        self,
        id_revision: str,
        nombre_revisor: str,
        id_aeronave_revisada: str,
        fecha: date,
        lista_marcianos_a_bordo: List[str],
        estado: EstadoRevision = EstadoRevision.REGISTRADA_HISTORICA,
    ) -> None:
        if not id_revision or not id_revision.strip():
            raise IntegrityConstraintError("El identificador de la revisión es obligatorio.")
        if not nombre_revisor or not nombre_revisor.strip():
            raise IntegrityConstraintError("El nombre del revisor es obligatorio.")
        if not id_aeronave_revisada or not id_aeronave_revisada.strip():
            raise IntegrityConstraintError("El identificador de la aeronave revisada es obligatorio.")

        object.__setattr__(self, "_id_revision", id_revision.strip())
        object.__setattr__(self, "_nombre_revisor", nombre_revisor.strip())
        object.__setattr__(self, "_id_aeronave_revisada", id_aeronave_revisada.strip())
        object.__setattr__(
            self,
            "_fecha",
            fecha if isinstance(fecha, date) else date.fromisoformat(str(fecha)),
        )
        object.__setattr__(
            self,
            "_lista_marcianos_a_bordo",
            tuple(dict.fromkeys(str(m).strip() for m in lista_marcianos_a_bordo if str(m).strip())),
        )
        object.__setattr__(self, "_estado", estado)
        object.__setattr__(self, "_frozen", True)

    def __setattr__(self, name: str, value: object) -> None:
        if getattr(self, "_frozen", False):
            raise IntegrityConstraintError(
                "Los registros históricos de revisión no pueden modificarse ni perder los pasajeros capturados en el momento de la revisión."
            )
        super().__setattr__(name, value)

    def __delattr__(self, name: str) -> None:
        if getattr(self, "_frozen", False):
            raise IntegrityConstraintError(
                "Los registros históricos de revisión no pueden modificarse ni perder los pasajeros capturados en el momento de la revisión."
            )
        super().__delattr__(name)

    @property
    def idRevision(self) -> str:
        return self._id_revision

    @property
    def nombreRevisor(self) -> str:
        return self._nombre_revisor

    @property
    def idAeronaveRevisada(self) -> str:
        return self._id_aeronave_revisada

    @property
    def fecha(self) -> date:
        return self._fecha

    @property
    def listaMarcianosABordo(self) -> Tuple[str, ...]:
        return self._lista_marcianos_a_bordo

    @property
    def numMarcianosRevisados(self) -> int:
        """Atributo derivado: card(listaMarcianosABordo)."""
        return len(self._lista_marcianos_a_bordo)

    @property
    def estado(self) -> EstadoRevision:
        return self._estado

    def to_dict(self) -> dict:
        return {
            "idRevision": self._id_revision,
            "nombreRevisor": self._nombre_revisor,
            "idAeronaveRevisada": self._id_aeronave_revisada,
            "fecha": self._fecha.isoformat(),
            "listaMarcianosABordo": list(self._lista_marcianos_a_bordo),
            "numMarcianosRevisados": self.numMarcianosRevisados,
            "estado": self._estado.value,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Revision":
        return cls(
            id_revision=data["idRevision"],
            nombre_revisor=data["nombreRevisor"],
            id_aeronave_revisada=data["idAeronaveRevisada"],
            fecha=date.fromisoformat(str(data["fecha"])),
            lista_marcianos_a_bordo=list(data.get("listaMarcianosABordo", [])),
            estado=EstadoRevision(
                data.get("estado", EstadoRevision.REGISTRADA_HISTORICA.value)
            ),
        )

"""
Máquinas de Estado (DTE - Dynamic Transition Diagrams) del Modelo Dinámico OO-Method.
Define los estados válidos y las transiciones permitidas para cada clase.
"""
from enum import Enum
from typing import Dict, Set, Tuple
from app.domain.exceptions import InvalidStateTransitionError


class EstadoNaveNodriza(str, Enum):
    ACTIVA = "Activa"


class EstadoAeronave(str, Enum):
    OPERATIVA_SIN_PASAJEROS = "OperativaSinPasajeros"
    OPERATIVA_CON_PASAJEROS = "OperativaConPasajeros"
    OPERATIVA_CAPACIDAD_COMPLETA = "OperativaCapacidadCompleta"


class EstadoPasajero(str, Enum):
    REGISTRADO_EN_TIERRA = "RegistradoEnTierra"
    EN_VUELO = "EnVuelo"


class EstadoRevision(str, Enum):
    REGISTRADA_HISTORICA = "RegistradaHistorica"


NAVE_NODRIZA_ALLOWED_EVENTS: Dict[EstadoNaveNodriza, Set[str]] = {
    EstadoNaveNodriza.ACTIVA: {"modificarNombreNaveNodriza"},
}

AERONAVE_ALLOWED_EVENTS: Dict[EstadoAeronave, Set[str]] = {
    EstadoAeronave.OPERATIVA_SIN_PASAJEROS: {
        "asignarPasajeroAeronave",
        "registrarRevisionAeronave",
    },
    EstadoAeronave.OPERATIVA_CON_PASAJEROS: {
        "asignarPasajeroAeronave",
        "bajarPasajeroAeronave",
        "registrarRevisionAeronave",
    },
    EstadoAeronave.OPERATIVA_CAPACIDAD_COMPLETA: {
        "bajarPasajeroAeronave",
        "registrarRevisionAeronave",
    },
}

PASAJERO_ALLOWED_EVENTS: Dict[EstadoPasajero, Set[str]] = {
    EstadoPasajero.REGISTRADO_EN_TIERRA: {"asignarPasajeroAeronave"},
    EstadoPasajero.EN_VUELO: {"bajarPasajeroAeronave"},
}

REVISION_ALLOWED_EVENTS: Dict[EstadoRevision, Set[str]] = {
    EstadoRevision.REGISTRADA_HISTORICA: set(),
}


def assert_transition_allowed(
    entity_name: str,
    current_state: Enum,
    event_name: str,
    allowed_map: Dict[Enum, Set[str]],
) -> None:
    """Verifica que el evento esté permitido en el estado DTE actual."""
    allowed = allowed_map.get(current_state, set())
    if event_name not in allowed:
        raise InvalidStateTransitionError(
            entity=entity_name,
            current_state=current_state.value,
            event_name=event_name,
        )


def compute_next_aeronave_state(num_pasajeros: int, max_marcianos: int) -> EstadoAeronave:
    """Calcula el estado DTE de Aeronave según su ocupación actual."""
    if num_pasajeros <= 0:
        return EstadoAeronave.OPERATIVA_SIN_PASAJEROS
    if num_pasajeros < max_marcianos:
        return EstadoAeronave.OPERATIVA_CON_PASAJEROS
    return EstadoAeronave.OPERATIVA_CAPACIDAD_COMPLETA

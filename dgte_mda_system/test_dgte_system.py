"""
Pruebas automatizadas que verifican la equivalencia funcional con la Especificación Conceptual.
"""
from datetime import date
from pathlib import Path
import pytest

from app.application.service import DGTEService
from app.domain.entities import AgenteDGTE
from app.domain.exceptions import IntegrityConstraintError, PreconditionError
from app.persistence.json_orm import JsonORMRepository


@pytest.fixture()
def service(tmp_path: Path) -> DGTEService:
    repo = JsonORMRepository(db_path=tmp_path / "test_state.json")
    return DGTEService(repository=repo)


@pytest.fixture()
def agente() -> AgenteDGTE:
    return AgenteDGTE(nombre="Inspectora Elena Ruiz", rol="EmpleadoDGTE")


def test_flujo_completo_y_atributos_derivados(service: DGTEService, agente: AgenteDGTE):
    service.crearNaveNodriza("NN-01", "Nodriza Alfa", agente)
    service.crearNaveNodriza("NN-02", "Nodriza Beta", agente)

    # Precondición duplicado
    with pytest.raises(PreconditionError) as exc:
        service.crearNaveNodriza("NN-01", "Duplicada", agente)
    assert "Ya existe una nave nodriza registrada con ese identificador." in str(exc.value)

    # Modificar nombre
    res_mod = service.modificarNombreNaveNodriza("NN-01", "Nodriza Alfa Prime", agente)
    assert res_mod["entidad"]["nombreNaveNodriza"] == "Nodriza Alfa Prime"

    # Crear aeronave con maxMarcianos = 2 y ruta circular
    res_aero = service.crearAeronave("AE-01", "Sonda Circular", 2, "NN-01", "NN-01", agente)
    assert res_aero["entidad"]["plazasDisponibles"] == 2
    assert res_aero["entidad"]["esRutaCircular"] is True
    assert res_aero["entidad"]["estado"] == "OperativaSinPasajeros"

    # Crear pasajero y embarcar
    service.crearPasajero("P-01", "Marciano Uno", agente)
    service.asignarPasajeroAeronave("P-01", "AE-01", agente)

    # Transacción altaYAsignarPasajero llena capacidad -> OperativaCapacidadCompleta
    res_tx = service.altaYAsignarPasajero("P-02", "Marciano Dos", "AE-01", agente)
    assert res_tx["aeronave"]["numPasajerosActuales"] == 2
    assert res_tx["aeronave"]["plazasDisponibles"] == 0
    assert res_tx["aeronave"]["estado"] == "OperativaCapacidadCompleta"

    # Tercer pasajero debe fallar por capacidad máxima
    with pytest.raises(PreconditionError) as exc_cap:
        service.altaYAsignarPasajero("P-03", "Marciano Tres", "AE-01", agente)
    assert "capacidad máxima" in str(exc_cap.value)

    # Registrar revisión histórica y verificar inmutabilidad tras bajar pasajeros
    fecha_rev = date(2026, 12, 1)
    res_rev = service.registrarRevisionAeronave("REV-1", "Revisor Kael", "AE-01", fecha_rev, agente)
    assert res_rev["revision"]["numMarcianosRevisados"] == 2
    assert res_rev["revision"]["listaMarcianosABordo"] == ["P-01", "P-02"]

    # Segunda revisión el mismo día para la misma aeronave debe fallar
    with pytest.raises(PreconditionError):
        service.registrarRevisionAeronave("REV-2", "Revisor Kael", "AE-01", fecha_rev, agente)

    # Bajar pasajeros y confirmar que la revisión histórica conserva los 2 pasajeros
    service.bajarPasajeroAeronave("P-01", "AE-01", agente)
    service.bajarPasajeroAeronave("P-02", "AE-01", agente)
    estado = service.obtener_estado_completo()
    assert estado["aeronaves"][0]["estado"] == "OperativaSinPasajeros"
    assert estado["revisiones"][0]["numMarcianosRevisados"] == 2
    assert estado["revisiones"][0]["listaMarcianosABordo"] == ["P-01", "P-02"]

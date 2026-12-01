"""
Endpoints REST en FastAPI para todos los eventos, transacciones y consultas del sistema DGTE.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field

from app.application.service import DGTEService
from app.domain.entities import AgenteDGTE
from app.domain.exceptions import DomainError

router = APIRouter(prefix="/api", tags=["DGTE OO-Method"])


def get_service(request: Request) -> DGTEService:
    return request.app.state.service


def get_agente(
    x_agente_nombre: Optional[str] = Header(default="Inspectora Elena Ruiz"),
    x_agente_rol: Optional[str] = Header(default="EmpleadoDGTE"),
) -> AgenteDGTE:
    return AgenteDGTE(
        nombre=x_agente_nombre or "Inspectora Elena Ruiz",
        rol=x_agente_rol or "EmpleadoDGTE",
    )


class CrearNaveNodrizaRequest(BaseModel):
    p_idNaveNodriza: str = Field(..., min_length=1)
    p_nombreNaveNodriza: str = Field(..., min_length=1)
    agente_nombre: Optional[str] = None
    agente_rol: Optional[str] = None


class ModificarNombreNaveNodrizaRequest(BaseModel):
    p_idNaveNodriza: str = Field(..., min_length=1)
    p_nuevoNombre: str = ""
    agente_nombre: Optional[str] = None
    agente_rol: Optional[str] = None


class CrearAeronaveRequest(BaseModel):
    p_idAeronave: str = Field(..., min_length=1)
    p_nombreAeronave: str = Field(..., min_length=1)
    p_maxMarcianos: int
    p_idOrigen: str = Field(..., min_length=1)
    p_idDestino: str = Field(..., min_length=1)
    agente_nombre: Optional[str] = None
    agente_rol: Optional[str] = None


class CrearPasajeroRequest(BaseModel):
    p_idPasajero: str = Field(..., min_length=1)
    p_nombrePasajero: str = Field(..., min_length=1)
    agente_nombre: Optional[str] = None
    agente_rol: Optional[str] = None


class PasajeroAeronaveRequest(BaseModel):
    p_idPasajero: str = Field(..., min_length=1)
    p_idAeronave: str = Field(..., min_length=1)
    agente_nombre: Optional[str] = None
    agente_rol: Optional[str] = None


class AltaYAsignarPasajeroRequest(BaseModel):
    p_idPasajero: str = Field(..., min_length=1)
    p_nombrePasajero: str = Field(..., min_length=1)
    p_idAeronave: str = Field(..., min_length=1)
    agente_nombre: Optional[str] = None
    agente_rol: Optional[str] = None


class RegistrarRevisionRequest(BaseModel):
    p_idRevision: str = Field(..., min_length=1)
    p_nombreRevisor: str = Field(..., min_length=1)
    p_idAeronave: str = Field(..., min_length=1)
    p_fecha: date
    agente_nombre: Optional[str] = None
    agente_rol: Optional[str] = None


def _resolver_agente(
    default_agente: AgenteDGTE,
    nombre: Optional[str],
    rol: Optional[str],
) -> AgenteDGTE:
    return AgenteDGTE(
        nombre=nombre if (nombre and nombre.strip()) else default_agente.nombre,
        rol=rol if (rol and rol.strip()) else default_agente.rol,
    )


def _handle_domain_error(exc: DomainError) -> HTTPException:
    return HTTPException(
        status_code=422,
        detail={
            "error": exc.code,
            "mensaje": exc.message,
        },
    )


@router.get("/estado")
def obtener_estado(service: DGTEService = Depends(get_service)):
    return service.obtener_estado_completo()


@router.post("/naves-nodriza/crear")
def crear_nave_nodriza(
    payload: CrearNaveNodrizaRequest,
    service: DGTEService = Depends(get_service),
    agente: AgenteDGTE = Depends(get_agente),
):
    try:
        ag = _resolver_agente(agente, payload.agente_nombre, payload.agente_rol)
        return service.crearNaveNodriza(
            p_idNaveNodriza=payload.p_idNaveNodriza,
            p_nombreNaveNodriza=payload.p_nombreNaveNodriza,
            agente=ag,
        )
    except DomainError as exc:
        raise _handle_domain_error(exc) from exc


@router.post("/naves-nodriza/modificar-nombre")
def modificar_nombre_nave_nodriza(
    payload: ModificarNombreNaveNodrizaRequest,
    service: DGTEService = Depends(get_service),
    agente: AgenteDGTE = Depends(get_agente),
):
    try:
        ag = _resolver_agente(agente, payload.agente_nombre, payload.agente_rol)
        return service.modificarNombreNaveNodriza(
            p_idNaveNodriza=payload.p_idNaveNodriza,
            p_nuevoNombre=payload.p_nuevoNombre,
            agente=ag,
        )
    except DomainError as exc:
        raise _handle_domain_error(exc) from exc


@router.post("/aeronaves/crear")
def crear_aeronave(
    payload: CrearAeronaveRequest,
    service: DGTEService = Depends(get_service),
    agente: AgenteDGTE = Depends(get_agente),
):
    try:
        ag = _resolver_agente(agente, payload.agente_nombre, payload.agente_rol)
        return service.crearAeronave(
            p_idAeronave=payload.p_idAeronave,
            p_nombreAeronave=payload.p_nombreAeronave,
            p_maxMarcianos=payload.p_maxMarcianos,
            p_idOrigen=payload.p_idOrigen,
            p_idDestino=payload.p_idDestino,
            agente=ag,
        )
    except DomainError as exc:
        raise _handle_domain_error(exc) from exc


@router.post("/pasajeros/crear")
def crear_pasajero(
    payload: CrearPasajeroRequest,
    service: DGTEService = Depends(get_service),
    agente: AgenteDGTE = Depends(get_agente),
):
    try:
        ag = _resolver_agente(agente, payload.agente_nombre, payload.agente_rol)
        return service.crearPasajero(
            p_idPasajero=payload.p_idPasajero,
            p_nombrePasajero=payload.p_nombrePasajero,
            agente=ag,
        )
    except DomainError as exc:
        raise _handle_domain_error(exc) from exc


@router.post("/eventos/asignar-pasajero")
def asignar_pasajero_aeronave(
    payload: PasajeroAeronaveRequest,
    service: DGTEService = Depends(get_service),
    agente: AgenteDGTE = Depends(get_agente),
):
    try:
        ag = _resolver_agente(agente, payload.agente_nombre, payload.agente_rol)
        return service.asignarPasajeroAeronave(
            p_idPasajero=payload.p_idPasajero,
            p_idAeronave=payload.p_idAeronave,
            agente=ag,
        )
    except DomainError as exc:
        raise _handle_domain_error(exc) from exc


@router.post("/eventos/bajar-pasajero")
def bajar_pasajero_aeronave(
    payload: PasajeroAeronaveRequest,
    service: DGTEService = Depends(get_service),
    agente: AgenteDGTE = Depends(get_agente),
):
    try:
        ag = _resolver_agente(agente, payload.agente_nombre, payload.agente_rol)
        return service.bajarPasajeroAeronave(
            p_idPasajero=payload.p_idPasajero,
            p_idAeronave=payload.p_idAeronave,
            agente=ag,
        )
    except DomainError as exc:
        raise _handle_domain_error(exc) from exc


@router.post("/transacciones/alta-y-asignar-pasajero")
def alta_y_asignar_pasajero(
    payload: AltaYAsignarPasajeroRequest,
    service: DGTEService = Depends(get_service),
    agente: AgenteDGTE = Depends(get_agente),
):
    try:
        ag = _resolver_agente(agente, payload.agente_nombre, payload.agente_rol)
        return service.altaYAsignarPasajero(
            p_idPasajero=payload.p_idPasajero,
            p_nombrePasajero=payload.p_nombrePasajero,
            p_idAeronave=payload.p_idAeronave,
            agente=ag,
        )
    except DomainError as exc:
        raise _handle_domain_error(exc) from exc


@router.post("/revisiones/registrar")
def registrar_revision_aeronave(
    payload: RegistrarRevisionRequest,
    service: DGTEService = Depends(get_service),
    agente: AgenteDGTE = Depends(get_agente),
):
    try:
        ag = _resolver_agente(agente, payload.agente_nombre, payload.agente_rol)
        return service.registrarRevisionAeronave(
            p_idRevision=payload.p_idRevision,
            p_nombreRevisor=payload.p_nombreRevisor,
            p_idAeronave=payload.p_idAeronave,
            p_fecha=payload.p_fecha,
            agente=ag,
        )
    except DomainError as exc:
        raise _handle_domain_error(exc) from exc


@router.post("/sistema/reiniciar")
def reiniciar_sistema(
    service: DGTEService = Depends(get_service),
    agente: AgenteDGTE = Depends(get_agente),
):
    try:
        return service.reiniciar_datos(agente=agente)
    except DomainError as exc:
        raise _handle_domain_error(exc) from exc

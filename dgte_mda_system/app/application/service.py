"""
Capa de Aplicación / Servicios de Dominio OO-Method.
Orquesta eventos propios, eventos compartidos, transacciones locales y
contratos del Modelo de Agentes (Trabajador DGTE / Revisor DGTE).
"""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

from app.domain.entities import AgenteDGTE, Aeronave, NaveNodriza, Pasajero, Revision
from app.domain.exceptions import PreconditionError
from app.persistence.json_orm import JsonORMRepository


class DGTEService:
    """Servicio de aplicación que implementa todas las operaciones de la especificación."""

    def __init__(self, repository: JsonORMRepository) -> None:
        self._repo = repository

    def _verificar_agente(
        self, agente: Optional[AgenteDGTE], roles_permitidos: tuple[str, ...] = ("EmpleadoDGTE",)
    ) -> AgenteDGTE:
        if agente is None or not agente.nombre.strip():
            raise PreconditionError(
                "Debe especificarse un agente autorizado de la DGTE (Trabajador DGTE / Revisor DGTE)."
            )
        if agente.rol not in roles_permitidos:
            raise PreconditionError(
                f"El agente '{agente.nombre}' con rol '{agente.rol}' no tiene permiso para ejecutar esta operación."
            )
        return agente

    def pasajeroEstaABordo(self, p_idPasajero: str, p_idAeronave: str) -> bool:
        """Consulta auxiliar del dominio: indica si p_idPasajero está a bordo de p_idAeronave."""
        _, _, pasajeros, _ = self._repo.load_all()
        pax = pasajeros.get(p_idPasajero)
        if pax is None:
            return False
        return bool(pax.aBordo and pax.idAeronaveActual == p_idAeronave)

    # --- NaveNodriza ---

    def crearNaveNodriza(
        self,
        p_idNaveNodriza: str,
        p_nombreNaveNodriza: str,
        agente: Optional[AgenteDGTE] = None,
    ) -> Dict[str, Any]:
        self._verificar_agente(agente, ("EmpleadoDGTE",))
        naves, aeronaves, pasajeros, revisiones = self._repo.load_all()

        if p_idNaveNodriza in naves:
            raise PreconditionError(
                "Ya existe una nave nodriza registrada con ese identificador."
            )

        nave = NaveNodriza(
            id_nave_nodriza=p_idNaveNodriza,
            nombre_nave_nodriza=p_nombreNaveNodriza,
        )
        naves[nave.idNaveNodriza] = nave
        self._repo.save_all(naves, aeronaves, pasajeros, revisiones)
        return {"evento": "crearNaveNodriza", "entidad": nave.to_dict()}

    def modificarNombreNaveNodriza(
        self,
        p_idNaveNodriza: str,
        p_nuevoNombre: str,
        agente: Optional[AgenteDGTE] = None,
    ) -> Dict[str, Any]:
        self._verificar_agente(agente, ("EmpleadoDGTE",))
        naves, aeronaves, pasajeros, revisiones = self._repo.load_all()

        nave = naves.get(p_idNaveNodriza)
        if nave is None:
            raise PreconditionError(
                f"No existe una nave nodriza registrada con el identificador '{p_idNaveNodriza}'."
            )

        nave.modificarNombreNaveNodriza(p_nuevoNombre=p_nuevoNombre)
        self._repo.save_all(naves, aeronaves, pasajeros, revisiones)
        return {"evento": "modificarNombreNaveNodriza", "entidad": nave.to_dict()}

    # --- Aeronave ---

    def crearAeronave(
        self,
        p_idAeronave: str,
        p_nombreAeronave: str,
        p_maxMarcianos: int,
        p_idOrigen: str,
        p_idDestino: str,
        agente: Optional[AgenteDGTE] = None,
    ) -> Dict[str, Any]:
        self._verificar_agente(agente, ("EmpleadoDGTE",))
        naves, aeronaves, pasajeros, revisiones = self._repo.load_all()

        condicion = (
            (p_idAeronave not in aeronaves)
            and (isinstance(p_maxMarcianos, int) and not isinstance(p_maxMarcianos, bool) and p_maxMarcianos > 0)
            and (p_idOrigen in naves)
            and (p_idDestino in naves)
        )
        if not condicion:
            raise PreconditionError(
                "No se puede crear la aeronave: revise que el ID sea único, la capacidad sea mayor que cero y las naves nodriza de origen y destino existan."
            )

        aeronave = Aeronave(
            id_aeronave=p_idAeronave,
            nombre_aeronave=p_nombreAeronave,
            max_marcianos=p_maxMarcianos,
            id_nave_nodriza_origen=p_idOrigen,
            id_nave_nodriza_destino=p_idDestino,
            num_pasajeros_actuales=0,
        )
        aeronaves[aeronave.idAeronave] = aeronave
        self._repo.save_all(naves, aeronaves, pasajeros, revisiones)
        return {"evento": "crearAeronave", "entidad": aeronave.to_dict()}

    # --- Pasajero ---

    def crearPasajero(
        self,
        p_idPasajero: str,
        p_nombrePasajero: str,
        agente: Optional[AgenteDGTE] = None,
    ) -> Dict[str, Any]:
        self._verificar_agente(agente, ("EmpleadoDGTE",))
        naves, aeronaves, pasajeros, revisiones = self._repo.load_all()

        if p_idPasajero in pasajeros:
            raise PreconditionError(
                "Ya existe un pasajero registrado con ese identificador."
            )

        pasajero = Pasajero(
            id_pasajero=p_idPasajero,
            nombre_pasajero=p_nombrePasajero,
            id_aeronave_actual=None,
            a_bordo=False,
        )
        pasajeros[pasajero.idPasajero] = pasajero
        self._repo.save_all(naves, aeronaves, pasajeros, revisiones)
        return {"evento": "crearPasajero", "entidad": pasajero.to_dict()}

    # --- Eventos Compartidos: asignarPasajeroAeronave & bajarPasajeroAeronave ---

    def asignarPasajeroAeronave(
        self,
        p_idPasajero: str,
        p_idAeronave: str,
        agente: Optional[AgenteDGTE] = None,
    ) -> Dict[str, Any]:
        self._verificar_agente(agente, ("EmpleadoDGTE",))
        naves, aeronaves, pasajeros, revisiones = self._repo.load_all()

        pasajero = pasajeros.get(p_idPasajero)
        if pasajero is None or pasajero.aBordo:
            raise PreconditionError(
                "El pasajero debe estar dado de alta y no encontrarse ya asignado a una aeronave."
            )

        aeronave = aeronaves.get(p_idAeronave)
        if aeronave is None:
            raise PreconditionError(
                f"No existe una aeronave registrada con el identificador '{p_idAeronave}'."
            )
        if not (aeronave.numPasajerosActuales < aeronave.maxMarcianos):
            raise PreconditionError(
                "No pueden subir más pasajeros: la aeronave ha alcanzado su capacidad máxima permitida."
            )

        pasajero.asignarPasajeroAeronave(p_idPasajero=p_idPasajero, p_idAeronave=p_idAeronave)
        aeronave.asignarPasajeroAeronave(p_idPasajero=p_idPasajero, p_idAeronave=p_idAeronave)

        self._repo.save_all(naves, aeronaves, pasajeros, revisiones)
        return {
            "evento": "asignarPasajeroAeronave",
            "pasajero": pasajero.to_dict(),
            "aeronave": aeronave.to_dict(),
        }

    def bajarPasajeroAeronave(
        self,
        p_idPasajero: str,
        p_idAeronave: str,
        agente: Optional[AgenteDGTE] = None,
    ) -> Dict[str, Any]:
        self._verificar_agente(agente, ("EmpleadoDGTE",))
        naves, aeronaves, pasajeros, revisiones = self._repo.load_all()

        pasajero = pasajeros.get(p_idPasajero)
        if pasajero is None:
            raise PreconditionError(
                "El pasajero no está subido en la aeronave indicada."
            )
        aeronave = aeronaves.get(p_idAeronave)
        if aeronave is None:
            raise PreconditionError(
                "El pasajero no se encuentra actualmente a bordo de la aeronave indicada."
            )

        esta_a_bordo_en_aero = bool(
            pasajero.aBordo and pasajero.idAeronaveActual == p_idAeronave
        )
        if not (aeronave.numPasajerosActuales > 0 and esta_a_bordo_en_aero):
            raise PreconditionError(
                "El pasajero no se encuentra actualmente a bordo de la aeronave indicada."
            )

        pasajero.bajarPasajeroAeronave(p_idPasajero=p_idPasajero, p_idAeronave=p_idAeronave)
        aeronave.bajarPasajeroAeronave(
            p_idPasajero=p_idPasajero,
            p_idAeronave=p_idAeronave,
            pasajero_esta_a_bordo=True,
        )

        self._repo.save_all(naves, aeronaves, pasajeros, revisiones)
        return {
            "evento": "bajarPasajeroAeronave",
            "pasajero": pasajero.to_dict(),
            "aeronave": aeronave.to_dict(),
        }

    # --- Transacción Local ---

    def altaYAsignarPasajero(
        self,
        p_idPasajero: str,
        p_nombrePasajero: str,
        p_idAeronave: str,
        agente: Optional[AgenteDGTE] = None,
    ) -> Dict[str, Any]:
        """
        Transacción local: crea el pasajero si no existe previamente
        y lo asigna a la aeronave indicada.
        """
        self._verificar_agente(agente, ("EmpleadoDGTE",))
        naves, aeronaves, pasajeros, revisiones = self._repo.load_all()

        aeronave = aeronaves.get(p_idAeronave)
        if aeronave is None:
            raise PreconditionError(
                f"No existe una aeronave registrada con el identificador '{p_idAeronave}'."
            )
        if not (aeronave.numPasajerosActuales < aeronave.maxMarcianos):
            raise PreconditionError(
                "No pueden subir más pasajeros: la aeronave ha alcanzado su capacidad máxima permitida."
            )

        pasajero = pasajeros.get(p_idPasajero)
        if pasajero is None:
            pasajero = Pasajero(
                id_pasajero=p_idPasajero,
                nombre_pasajero=p_nombrePasajero,
                id_aeronave_actual=None,
                a_bordo=False,
            )
            pasajeros[pasajero.idPasajero] = pasajero
        elif pasajero.aBordo:
            raise PreconditionError(
                "El pasajero debe estar dado de alta y no encontrarse ya asignado a una aeronave."
            )

        pasajero.asignarPasajeroAeronave(p_idPasajero=p_idPasajero, p_idAeronave=p_idAeronave)
        aeronave.asignarPasajeroAeronave(p_idPasajero=p_idPasajero, p_idAeronave=p_idAeronave)

        self._repo.save_all(naves, aeronaves, pasajeros, revisiones)
        return {
            "evento": "altaYAsignarPasajero",
            "pasajero": pasajero.to_dict(),
            "aeronave": aeronave.to_dict(),
        }

    # --- Revision ---

    def registrarRevisionAeronave(
        self,
        p_idRevision: str,
        p_nombreRevisor: str,
        p_idAeronave: str,
        p_fecha: date,
        agente: Optional[AgenteDGTE] = None,
    ) -> Dict[str, Any]:
        self._verificar_agente(agente, ("EmpleadoDGTE",))
        naves, aeronaves, pasajeros, revisiones = self._repo.load_all()

        id_rev_duplicado = any(r.idRevision == p_idRevision for r in revisiones)
        aeronave = aeronaves.get(p_idAeronave)
        rev_diaria_duplicada = any(
            r.idAeronaveRevisada == p_idAeronave and r.fecha == p_fecha
            for r in revisiones
        )

        if id_rev_duplicado or aeronave is None or rev_diaria_duplicada:
            raise PreconditionError(
                "No se puede registrar la revisión: el ID de revisión ya existe, la aeronave no existe o ya hay una revisión registrada para esa aeronave en esa fecha."
            )

        marcianos_a_bordo = [
            p.idPasajero
            for p in pasajeros.values()
            if p.aBordo and p.idAeronaveActual == p_idAeronave
        ]

        revision = aeronave.registrarRevisionAeronave(
            p_idRevision=p_idRevision,
            p_nombreRevisor=p_nombreRevisor,
            p_idAeronave=p_idAeronave,
            p_fecha=p_fecha,
            marcianos_a_bordo=marcianos_a_bordo,
        )
        revisiones.append(revision)

        self._repo.save_all(naves, aeronaves, pasajeros, revisiones)
        return {
            "evento": "registrarRevisionAeronave",
            "revision": revision.to_dict(),
            "aeronave": aeronave.to_dict(),
        }

    # --- Consultas de Estado del Sistema ---

    def obtener_estado_completo(self) -> Dict[str, Any]:
        naves, aeronaves, pasajeros, revisiones = self._repo.load_all()
        return {
            "naves_nodriza": [n.to_dict() for n in naves.values()],
            "aeronaves": [a.to_dict() for a in aeronaves.values()],
            "pasajeros": [p.to_dict() for p in pasajeros.values()],
            "revisiones": [r.to_dict() for r in revisiones],
        }

    def reiniciar_datos(self, agente: Optional[AgenteDGTE] = None) -> Dict[str, Any]:
        self._verificar_agente(agente, ("EmpleadoDGTE",))
        self._repo.reset_database()
        return {"status": "reiniciado", "estado": self.obtener_estado_completo()}

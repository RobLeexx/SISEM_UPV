"""
Excepciones de Dominio basadas en Precondiciones, Reglas de Integridad
y Transiciones de Estado (DTE) del modelo conceptual OO-Method.
"""


class DomainError(Exception):
    """Excepción base para violaciones de reglas de dominio OO-Method."""

    def __init__(self, message: str, code: str = "DOMAIN_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class PreconditionError(DomainError):
    """Se lanza cuando falla una precondición de servicio/evento."""

    def __init__(self, message: str) -> None:
        super().__init__(message=message, code="PRECONDITION_FAILED")


class IntegrityConstraintError(DomainError):
    """Se lanza cuando se viola una restricción estática o dinámica de integridad."""

    def __init__(self, message: str) -> None:
        super().__init__(message=message, code="INTEGRITY_CONSTRAINT_VIOLATION")


class InvalidStateTransitionError(DomainError):
    """Se lanza cuando un evento no está permitido desde el estado DTE actual."""

    def __init__(self, entity: str, current_state: str, event_name: str) -> None:
        msg = (
            f"Transición de estado no permitida en {entity}: el evento "
            f"'{event_name}' no es válido desde el estado '{current_state}'."
        )
        super().__init__(message=msg, code="INVALID_STATE_TRANSITION")

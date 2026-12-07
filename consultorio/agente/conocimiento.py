"""Búsqueda en la base de conocimiento pública del consultorio.

Los documentos (políticas, servicios y perfiles profesionales de los
doctores) viven en Azure Blob Storage y se indexan en Azure AI Search. Este
módulo solo consulta el índice: nunca lo modifica ni recibe datos de
pacientes.

Variables de entorno:

- ``AZURE_SEARCH_ENDPOINT``: ``https://<servicio>.search.windows.net``.
- ``AZURE_SEARCH_INDEX``: nombre del índice.
- ``AZURE_SEARCH_KEY``: query key (nunca la admin key).
- ``AZURE_SEARCH_FILTER``: filtro OData opcional; por defecto
  ``es_publico eq true``. Vacío desactiva el filtro.
"""

import logging
import os

_registro = logging.getLogger(__name__)

RESULTADOS_MAXIMOS = 4


def _configuracion():
    endpoint = (os.getenv("AZURE_SEARCH_ENDPOINT") or "").strip()
    indice = (os.getenv("AZURE_SEARCH_INDEX") or "").strip()
    clave = (os.getenv("AZURE_SEARCH_KEY") or "").strip()
    return endpoint, indice, clave


def _filtro():
    """Filtro OData para limitar la búsqueda a documentos públicos."""
    valor = os.getenv("AZURE_SEARCH_FILTER")
    if valor is None:
        return "es_publico eq true"
    return valor.strip()


def conocimiento_configurado():
    """Indica si el índice de Azure AI Search está configurado."""
    return all(_configuracion())


def _crear_cliente(endpoint, indice, clave):
    """Crea el cliente de búsqueda (importación perezosa del SDK)."""
    from azure.core.credentials import AzureKeyCredential
    from azure.search.documents import SearchClient

    return SearchClient(
        endpoint=endpoint,
        index_name=indice,
        credential=AzureKeyCredential(clave),
    )


def _texto(documento, campo):
    valor = documento.get(campo)
    return str(valor).strip() if valor is not None else ""


def _normalizar(documento):
    return {
        "titulo": _texto(documento, "titulo") or "Documento del consultorio",
        "fragmento": _texto(documento, "fragmento"),
        "fuente": _texto(documento, "fuente"),
        "tipo": _texto(documento, "tipo"),
    }


def buscar_conocimiento(consulta):
    """Busca fragmentos públicos relacionados con la consulta.

    Devuelve ``{"success": True, "resultados": [...]}`` con ``titulo``,
    ``fragmento``, ``fuente`` y ``tipo`` para que el agente pueda citar el
    documento. Ante cualquier fallo devuelve ``success=False`` con un
    mensaje genérico, sin exponer detalles internos al modelo.
    """
    endpoint, indice, clave = _configuracion()
    if not all((endpoint, indice, clave)):
        return {
            "success": False,
            "mensaje": "La base de conocimiento no está configurada.",
        }

    consulta = (consulta or "").strip()
    if not consulta:
        return {
            "success": False,
            "mensaje": "Falta el texto que se desea buscar.",
        }

    try:
        cliente = _crear_cliente(endpoint, indice, clave)
    except ImportError:
        _registro.warning(
            "Falta la dependencia azure-search-documents; no se puede "
            "consultar la base de conocimiento."
        )
        return {
            "success": False,
            "mensaje": "La base de conocimiento no está disponible.",
        }

    filtro = _filtro() or None
    try:
        filas = cliente.search(
            search_text=consulta,
            top=RESULTADOS_MAXIMOS,
            filter=filtro,
        )
        resultados = [
            datos
            for datos in (_normalizar(fila) for fila in filas)
            if datos["fragmento"]
        ]
    except Exception as error:  # el SDK falla por red, clave o índice
        _registro.warning(
            "No se pudo consultar la base de conocimiento: %s", error
        )
        return {
            "success": False,
            "mensaje": "No se pudo consultar la base de conocimiento.",
        }

    if not resultados:
        return {
            "success": True,
            "resultados": [],
            "mensaje": "No encontré documentos relacionados con la consulta.",
        }

    return {"success": True, "resultados": resultados}

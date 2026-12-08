"""Indexa los documentos públicos del consultorio en Azure AI Search.

Uso:

    export AZURE_SEARCH_ENDPOINT="https://<servicio>.search.windows.net"
    export AZURE_SEARCH_INDEX="clinica-documentos-..."
    export AZURE_SEARCH_ADMIN_KEY="<admin key>"
    python -m scripts.indexar_documentos

Los PDFs viven en ``documents/``. El script crea el índice si no existe y
sube los fragmentos con los campos que consume
:func:`consultorio.agente.conocimiento.buscar_conocimiento`.

El índice solo contiene documentos públicos: políticas, servicios y perfiles
profesionales. Nunca debe apuntar a historias clínicas ni datos de pacientes.
"""

import argparse
import hashlib
import os
import re
import sys
from pathlib import Path

from pypdf import PdfReader

TITULOS = {
    "politicas.pdf": "Políticas del Establecimiento",
    "servicios.pdf": "Servicios",
    "perfiles_profesionales.pdf": "Perfiles Profesionales",
}

TIPOS = {
    "politicas.pdf": "politica",
    "servicios.pdf": "servicio",
    "perfiles_profesionales.pdf": "doctor",
}

ENCABEZADOS = (
    "CENTRO DE ATENCIÓN PSICOLÓGICA INTEGRAL",
    "Documento informativo",
)

MAXIMO_CARACTERES = 700


def _limpio(texto):
    """Quita encabezados y pies repetidos de cada página."""
    lineas = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea:
            continue
        if linea.startswith(ENCABEZADOS):
            continue
        lineas.append(linea)
    return "\n".join(lineas)


def _trocear(texto, maximo=MAXIMO_CARACTERES):
    """Agrupa oraciones y líneas en fragmentos hasta ``maximo`` caracteres."""
    piezas = [
        pieza.strip()
        for pieza in re.split(r"\n|(?<=[.!?])\s+", texto)
        if pieza and pieza.strip()
    ]
    fragmentos, actual = [], ""
    for pieza in piezas:
        if actual and len(actual) + len(pieza) + 1 > maximo:
            fragmentos.append(actual)
            actual = pieza
        else:
            actual = f"{actual} {pieza}".strip()
    if actual:
        fragmentos.append(actual)
    return fragmentos


def _secciones(nombre, texto):
    """Divide el documento en secciones con un título legible."""
    if nombre == "politicas.pdf":
        partes = re.split(r"(?m)^(?=\d+\.\s)", texto)
        for parte in partes:
            lineas = parte.splitlines()
            if lineas:
                yield lineas[0].strip(), "\n".join(lineas)
        return

    if nombre == "perfiles_profesionales.pdf":
        partes = re.split(r"(?m)^(?=[A-Z]{2}$)", texto)
        for parte in partes:
            lineas = parte.splitlines()
            if len(lineas) < 3 or not re.fullmatch(r"[A-Z]{2}", lineas[0]):
                continue
            nombre_profesional = lineas[1].strip()
            cuerpo = "\n".join(lineas[1:])
            yield f"Perfil de {nombre_profesional}", cuerpo
        return

    if nombre == "servicios.pdf":
        partes = re.split(
            r"(?m)^(?=Servicio de Mentoría|Medicina Psicológica"
            r"|Servicio a Domicilio|Horario general)",
            texto,
        )
        for parte in partes:
            parte = parte.strip()
            if not parte:
                continue
            titulo = parte.splitlines()[0].strip()
            if titulo.startswith("Horario general"):
                titulo = "Horario general de atención"
            for fragmento in _trocear(parte):
                yield titulo, fragmento
        return

    for fragmento in _trocear(texto):
        yield TITULOS.get(nombre, nombre), fragmento


def documentos(documentos_dir):
    """Genera los registros que se suben al índice."""
    registros = []
    for pdf in sorted(Path(documentos_dir).glob("*.pdf")):
        lector = PdfReader(str(pdf))
        texto = "\n".join(
            _limpio(pagina.extract_text() or "") for pagina in lector.pages
        )
        for titulo, fragmento in _secciones(pdf.name, texto):
            fragmento = fragmento.strip()
            if len(fragmento) < 40:
                continue
            clave = f"{pdf.name}|{titulo}|{fragmento}"
            resumen = hashlib.sha256(clave.encode("utf-8"))
            registros.append(
                {
                    "id": resumen.hexdigest()[:32],
                    "titulo": titulo[:200],
                    "fragmento": fragmento[:4000],
                    "fuente": pdf.name,
                    "tipo": TIPOS.get(pdf.name, "documento"),
                    "es_publico": True,
                }
            )
    return registros


def _configuracion():
    endpoint = (os.getenv("AZURE_SEARCH_ENDPOINT") or "").strip()
    indice = (os.getenv("AZURE_SEARCH_INDEX") or "").strip()
    admin_key = (os.getenv("AZURE_SEARCH_ADMIN_KEY") or "").strip()
    faltantes = [
        nombre
        for nombre, valor in (
            ("AZURE_SEARCH_ENDPOINT", endpoint),
            ("AZURE_SEARCH_INDEX", indice),
            ("AZURE_SEARCH_ADMIN_KEY", admin_key),
        )
        if not valor
    ]
    if faltantes:
        raise SystemExit("Faltan variables: " + ", ".join(faltantes))
    return endpoint, indice, admin_key


def _crear_indice(endpoint, indice, admin_key, recrear=False):
    from azure.core.credentials import AzureKeyCredential
    from azure.search.documents.indexes import SearchIndexClient
    from azure.search.documents.indexes.models import (
        SearchableField,
        SearchFieldDataType,
        SearchIndex,
        SimpleField,
    )

    cliente = SearchIndexClient(
        endpoint=endpoint, credential=AzureKeyCredential(admin_key)
    )
    if recrear:
        try:
            cliente.delete_index(indice)
            print(f"Índice {indice} borrado para recrearlo.")
        except Exception:
            pass

    campos = [
        SimpleField(
            name="id", type=SearchFieldDataType.String, key=True
        ),
        SearchableField(
            name="titulo",
            type=SearchFieldDataType.String,
            analyzer_name="es.lucene",
        ),
        SearchableField(
            name="fragmento",
            type=SearchFieldDataType.String,
            analyzer_name="es.lucene",
        ),
        SimpleField(
            name="fuente",
            type=SearchFieldDataType.String,
            filterable=True,
            facetable=True,
        ),
        SimpleField(
            name="tipo",
            type=SearchFieldDataType.String,
            filterable=True,
            facetable=True,
        ),
        SimpleField(
            name="es_publico",
            type=SearchFieldDataType.Boolean,
            filterable=True,
        ),
    ]
    cliente.create_or_update_index(
        SearchIndex(name=indice, fields=campos)
    )
    return cliente


def indexar(documentos_dir, recrear=False):
    """Crea el índice, sube los fragmentos y devuelve el total."""
    endpoint, indice, admin_key = _configuracion()
    registros = documentos(documentos_dir)
    if not registros:
        raise SystemExit(
            f"No se encontraron PDFs en {documentos_dir}."
        )

    _crear_indice(endpoint, indice, admin_key, recrear=recrear)

    from azure.core.credentials import AzureKeyCredential
    from azure.search.documents import SearchClient

    cliente = SearchClient(
        endpoint=endpoint,
        index_name=indice,
        credential=AzureKeyCredential(admin_key),
    )
    resultado = cliente.upload_documents(documents=registros)
    fallidos = [r for r in resultado if not r.succeeded]
    if fallidos:
        for fallo in fallidos:
            print(
                f"No se pudo subir {fallo.key}: {fallo.error_message}",
                file=sys.stderr,
            )
        raise SystemExit(f"{len(fallidos)} fragmentos fallaron.")
    return len(registros)


def main():
    parser = argparse.ArgumentParser(
        description="Indexa los PDFs públicos en Azure AI Search."
    )
    parser.add_argument(
        "--documentos",
        default="documents",
        help="Carpeta con los PDFs (por defecto: documents).",
    )
    parser.add_argument(
        "--recrear",
        action="store_true",
        help="Borra y recrea el índice antes de subir.",
    )
    parser.add_argument(
        "--solo-listar",
        action="store_true",
        help="Muestra los fragmentos sin tocar Azure.",
    )
    args = parser.parse_args()

    if args.solo_listar:
        for registro in documentos(args.documentos):
            print(f"[{registro['tipo']}] {registro['titulo']}")
            print(registro["fragmento"])
            print("-" * 60)
        return

    total = indexar(args.documentos, recrear=args.recrear)
    print(f"{total} fragmentos indexados en Azure AI Search.")


if __name__ == "__main__":
    main()

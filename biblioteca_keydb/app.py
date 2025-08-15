# app.py
from __future__ import annotations
import json
from typing import Optional, Dict, Iterable, Tuple
from redis.exceptions import RedisError
from db_kv import get_r, key_book, key_seq

r = get_r()

# ---------------- Helpers ----------------

def to_bool(s: str) -> bool:
    return s.strip().lower() in ("s", "si", "sí", "y", "yes", "1", "true")

def _iter_books() -> Iterable[Tuple[str, Dict]]:
    """Itera sobre todos los libros escaneando '...:libro:*'."""
    pattern = key_book("*")
    for k in r.scan_iter(pattern):
        raw = r.get(k)
        if not raw:
            continue
        try:
            doc = json.loads(raw)
        except json.JSONDecodeError:
            continue
        # id = la parte final de la clave después del último ':'
        book_id = k.split(":")[-1]
        yield book_id, doc

def _print_header():
    print("\nID  | TÍTULO                              | AUTOR                 | GÉNERO          | ESTADO")
    print("-" * 95)

def _print_book(book_id: str, doc: Dict):
    estado = "Leído" if doc.get("leido") else "No leído"
    print(f"{book_id:>3} | {doc.get('titulo','')[:34]:<34} | {doc.get('autor','')[:20]:<20} | "
          f"{doc.get('genero','')[:14]:<14} | {estado}")

# ---------------- CRUD ----------------

def agregar_libro(titulo: str, autor: str, genero: str, leido: bool = False) -> None:
    try:
        # ID autoincremental atómico
        new_id = r.incr(key_seq())
        k = key_book(str(new_id))
        doc = {"titulo": titulo.strip(), "autor": autor.strip(), "genero": genero.strip(), "leido": bool(leido)}
        r.set(k, json.dumps(doc))
        print(f"✅ Libro agregado. id = {new_id}")
    except RedisError as e:
        print(f"❌ Error al agregar: {e}")

def actualizar_libro(book_id: str, *,
                     titulo: Optional[str] = None,
                     autor: Optional[str] = None,
                     genero: Optional[str] = None,
                     leido: Optional[bool] = None) -> None:
    try:
        k = key_book(book_id)
        raw = r.get(k)
        if not raw:
            print("⚠️  Libro no encontrado.")
            return
        doc = json.loads(raw)
        if titulo and titulo.strip(): doc["titulo"] = titulo.strip()
        if autor and autor.strip():   doc["autor"]  = autor.strip()
        if genero and genero.strip(): doc["genero"] = genero.strip()
        if leido is not None:         doc["leido"]  = bool(leido)
        r.set(k, json.dumps(doc))
        print("✅ Libro actualizado.")
    except RedisError as e:
        print(f"❌ Error al actualizar: {e}")

def eliminar_libro(book_id: str) -> None:
    try:
        k = key_book(book_id)
        deleted = r.delete(k)
        if deleted == 0:
            print("⚠️  Libro no encontrado.")
        else:
            print("🗑️  Libro eliminado.")
    except RedisError as e:
        print(f"❌ Error al eliminar: {e}")

def listar_libros() -> None:
    try:
        libros = sorted(_iter_books(), key=lambda x: int(x[0]))
        if not libros:
            print("No hay libros registrados.")
            return
        _print_header()
        for book_id, doc in libros:
            _print_book(book_id, doc)
        print()
    except RedisError as e:
        print(f"❌ Error al listar: {e}")

def buscar_libros(texto: str, campo: str = "titulo") -> None:
    texto = texto.strip().lower()
    if not texto:
        print("Ingresa un texto para buscar.")
        return
    if campo not in ("titulo", "autor", "genero"):
        campo = "titulo"

    try:
        resultados = []
        for book_id, doc in _iter_books():
            valor = str(doc.get(campo, "")).lower()
            if texto in valor:
                resultados.append((book_id, doc))
        if not resultados:
            print("Sin coincidencias.")
            return
        _print_header()
        for book_id, doc in resultados:
            _print_book(book_id, doc)
        print()
    except RedisError as e:
        print(f"❌ Error en búsqueda: {e}")

# ---------------- Menú CLI ----------------

def menu():
    opciones = {
        "1": "Agregar nuevo libro",
        "2": "Actualizar información de un libro (por ID)",
        "3": "Eliminar libro existente (por ID)",
        "4": "Ver listado de libros",
        "5": "Buscar libros (por título / autor / género)",
        "6": "Salir"
    }
    while True:
        print("\n=== BIBLIOTECA (KeyDB/Redis) ===")
        for k, v in opciones.items():
            print(f"{k}. {v}")
        op = input("Elige una opción: ").strip()

        if op == "1":
            titulo = input("Título: ")
            autor  = input("Autor: ")
            genero = input("Género: ")
            leido  = to_bool(input("¿Leído? [s/n]: "))
            agregar_libro(titulo, autor, genero, leido)

        elif op == "2":
            book_id = input("ID del libro a actualizar: ").strip()
            print("Deja el campo vacío para NO modificarlo.")
            titulo = input("Nuevo título: ")
            autor  = input("Nuevo autor: ")
            genero = input("Nuevo género: ")
            leido_raw = input("Nuevo estado (leído: s/n, vacío = sin cambio): ").strip().lower()
            leido = None
            if leido_raw in ("s","si","sí","y","yes","1","true","n","no","0","false"):
                leido = leido_raw in ("s","si","sí","y","yes","1","true")
            actualizar_libro(book_id, titulo=titulo or None, autor=autor or None,
                             genero=genero or None, leido=leido)

        elif op == "3":
            book_id = input("ID del libro a eliminar: ").strip()
            eliminar_libro(book_id)

        elif op == "4":
            listar_libros()

        elif op == "5":
            campo = input("Campo (titulo/autor/genero) [titulo]: ").strip().lower() or "titulo"
            texto = input(f"Texto a buscar en {campo}: ")
            buscar_libros(texto, campo)

        elif op == "6":
            print("¡Hasta luego!")
            break
        else:
            print("Opción no válida.")

if __name__ == "__main__":
    # Prueba de conexión simple
    try:
        r.ping()
    except Exception as e:
        print(f"❌ No se pudo conectar a KeyDB/Redis: {e}")
        raise SystemExit(1)
    menu()

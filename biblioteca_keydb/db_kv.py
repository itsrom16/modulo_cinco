# db_kv.py
import os
import redis
from dotenv import load_dotenv

load_dotenv()

HOST = os.getenv("KEYDB_HOST", "127.0.0.1")
PORT = int(os.getenv("KEYDB_PORT", "6379"))
PASSWORD = os.getenv("KEYDB_PASSWORD") or None
NAMESPACE = os.getenv("APP_NAMESPACE", "biblioteca")

def get_r() -> redis.Redis:
    """
    Cliente Redis/KeyDB con auto-decode de strings (str en lugar de bytes).
    """
    return redis.Redis(host=HOST, port=PORT, password=PASSWORD, decode_responses=True)

def key_book(book_id: str) -> str:
    return f"{NAMESPACE}:libro:{book_id}"

def key_seq() -> str:
    return f"{NAMESPACE}:libros:seq"

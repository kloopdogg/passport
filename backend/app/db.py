import os
from pathlib import Path
from urllib.parse import quote_plus
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

_engine = None
_SessionLocal = None


def _build_connection_string() -> str:
    server = os.environ["DB_SERVER"]
    database = os.environ["DB_NAME"]
    driver = "ODBC Driver 18 for SQL Server"

    # Azure: managed identity auth (no password)
    client_id = os.environ.get("AZURE_CLIENT_ID")
    if client_id:
        return (
            f"mssql+pyodbc://@{server}/{database}"
            f"?driver={driver}"
            f"&Authentication=ActiveDirectoryMsi"
            f"&UID={client_id}"
            f"&Encrypt=yes&TrustServerCertificate=no"
        )

    # Local: SQL auth
    user = os.environ["DB_USER"]
    password = quote_plus(os.environ["DB_PASSWORD"])
    return (
        f"mssql+pyodbc://{user}:{password}@{server}/{database}"
        f"?driver={driver}"
        f"&Encrypt=yes&TrustServerCertificate=yes"
    )


def get_engine():
    global _engine, _SessionLocal
    if _engine is None:
        _engine = create_engine(
            _build_connection_string(),
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
        )
        _SessionLocal = sessionmaker(bind=_engine, autocommit=False, autoflush=False)
    return _engine


def get_session_factory():
    get_engine()
    return _SessionLocal


def get_db():
    factory = get_session_factory()
    db: Session = factory()
    try:
        yield db
    finally:
        db.close()

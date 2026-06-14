import os
from typing import Annotated

import jwt
from jwt import PyJWKClient, ExpiredSignatureError, InvalidTokenError
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from .db import get_db
from .models import User

_bearer = HTTPBearer()

_jwks_client: PyJWKClient | None = None


def _get_jwks_client() -> PyJWKClient:
    global _jwks_client
    if _jwks_client is None:
        tenant = os.environ["ENTRA_TENANT_ID"]
        _jwks_client = PyJWKClient(
            f"https://login.microsoftonline.com/{tenant}/discovery/v2.0/keys",
            cache_keys=True,
            lifespan=3600,
        )
    return _jwks_client


def validate_token(token: str) -> dict:
    """Validate Entra Bearer token and return claims. Raises 401 on failure."""
    bypass_oid = os.environ.get("AUTH_BYPASS_OID")
    if bypass_oid:
        return {"oid": bypass_oid, "email": "dev@local", "name": "Dev User"}

    try:
        client = _get_jwks_client()
        signing_key = client.get_signing_key_from_jwt(token)
        tenant = os.environ["ENTRA_TENANT_ID"]
        audience = os.environ["ENTRA_CLIENT_ID"]
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=audience,
            issuer=f"https://login.microsoftonline.com/{tenant}/v2.0",
        )
        return claims
    except ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    claims = validate_token(credentials.credentials)
    oid = claims.get("oid")
    user = db.query(User).filter(User.entra_oid == oid).first()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return user


def require_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")
    return user


def require_manager(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role not in ("manager", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Manager role required")
    return user

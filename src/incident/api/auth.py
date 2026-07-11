from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from pydantic import BaseModel

from incident.config import get_settings
from incident.infrastructure.db.models import UserRole


class TokenData(BaseModel):
    sub: str
    role: str
    exp: datetime


def verify_password(plain: str, hashed: str) -> bool:
    import bcrypt
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_access_token(user_id: str, role: UserRole) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": user_id, "role": role.value, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> TokenData | None:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return TokenData(sub=payload["sub"], role=payload["role"], exp=payload["exp"])
    except JWTError:
        return None

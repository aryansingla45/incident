"""Seed development data."""

import asyncio
import uuid

import bcrypt
from sqlalchemy import select

from incident.infrastructure.db.models import User, UserRole
from incident.infrastructure.db.session import async_session_factory


async def seed_admin() -> None:
    async with async_session_factory() as session:
        result = await session.execute(select(User).where(User.email == "admin@incident.local"))
        if result.scalar_one_or_none() is not None:
            print("Admin user already exists")
            return

        hashed = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode()
        admin = User(
            id=uuid.uuid4(),
            email="admin@incident.local",
            hashed_password=hashed,
            role=UserRole.ADMIN,
            is_active=True,
        )
        session.add(admin)
        await session.commit()
        print("Created admin user: admin@incident.local / admin123")


if __name__ == "__main__":
    asyncio.run(seed_admin())

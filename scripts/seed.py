"""Seed development data — opt-in only. Production uses /api/v1/auth/register."""

import argparse
import asyncio
import os
import uuid

import bcrypt
from sqlalchemy import func, select

from incident.infrastructure.db.models import User, UserRole
from incident.infrastructure.db.session import async_session_factory


async def seed_admin(email: str, password: str, force: bool = False) -> None:
    if os.getenv("ENVIRONMENT", "development") in ("production", "staging") and not force:
        print("Refusing to seed in production. Register the first admin via POST /api/v1/auth/register")
        return

    async with async_session_factory() as session:
        count_result = await session.execute(select(func.count()).select_from(User))
        if (count_result.scalar() or 0) > 0 and not force:
            print("Users already exist. Use --force to add another admin.")
            return

        result = await session.execute(select(User).where(User.email == email))
        if result.scalar_one_or_none() is not None:
            print(f"User {email} already exists")
            return

        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        admin = User(
            id=uuid.uuid4(),
            email=email,
            hashed_password=hashed,
            role=UserRole.ADMIN,
            is_active=True,
        )
        session.add(admin)
        await session.commit()
        print(f"Created admin user: {email}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Optional dev admin bootstrap")
    parser.add_argument("--email", default="admin@incident.local")
    parser.add_argument("--password", default="admin123")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    asyncio.run(seed_admin(args.email, args.password, force=args.force))

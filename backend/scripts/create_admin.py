"""Script to create an admin user.

Usage:
    python scripts/create_admin.py
    python scripts/create_admin.py admin@opia.com admin123 "Admin User"
"""
import asyncio
import getpass
import sys
from uuid import uuid4

sys.path.insert(0, ".")

import bcrypt


async def create_admin(email: str, password: str, name: str):
    """Create admin user."""
    from app.core.database import AsyncSessionLocal
    from app.models.user import User, UserRole

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    async with AsyncSessionLocal() as session:
        user = User(
            id=str(uuid4()),
            email=email,
            name=name,
            role=UserRole.ADMIN,
            password_hash=password_hash,
            is_active=True,
        )
        session.add(user)
        await session.commit()
        print(f"Admin user '{email}' created successfully!")


async def main():
    if len(sys.argv) >= 4:
        # CLI mode: email, password, name
        email = sys.argv[1]
        password = sys.argv[2]
        name = sys.argv[3]
    else:
        # Interactive mode
        email = input("Email: ").strip()
        password = getpass.getpass("Password: ")
        name = input("Full Name: ").strip()

    if not email or not password or not name:
        print("All fields are required!")
        return

    await create_admin(email, password, name)


if __name__ == "__main__":
    asyncio.run(main())

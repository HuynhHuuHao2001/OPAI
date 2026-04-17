# OPIA - Hướng Dẫn Cài Đặt Từ Đầu

## Mục lục
1. [Yêu cầu hệ thống](#1-yêu-cầu-hệ-thống)
2. [Backend Setup](#2-backend-setup)
3. [Tạo User Admin đầu tiên](#3-tạo-user-admin-đầu-tiên)
4. [Frontend Setup](#4-frontend-setup)
5. [Chạy và Test](#5-chạy-và-test)

---

## 1. Yêu cầu hệ thống

### Prerequisites
- **Python**: 3.10+
- **Node.js**: 18+
- **PostgreSQL**: 15+ (hoặc Docker)
- **Git**

### Cài đặt PostgreSQL (Windows)

```powershell
# Sử dụng Chocolatey
choco install postgresql

# Hoặc Docker
docker run -d --name opia-postgres \
  -e POSTGRES_USER=opia \
  -e POSTGRES_PASSWORD=opia_password \
  -e POSTGRES_DB=opia \
  -p 5432:5432 \
  postgres:15
```

### Cài đặt Python

```powershell
# Kiểm tra phiên bản Python
python --version

# Tạo virtual environment
cd backend
python -m venv venv
.\venv\Scripts\activate
```

---

## 2. Backend Setup

### 2.1 Clone và cài đặt dependencies

```bash
# Di chuyển vào thư mục backend
cd backend

# Cài đặt dependencies
pip install -r requirements.txt
```

### 2.2 Tạo file .env

```bash
# Copy file mẫu
cp .env.example .env
```

### 2.3 Cấu hình .env

```env
# Required - MUST be at least 32 characters
SECRET_KEY=your-secret-key-min-256-bits-change-this-in-production
JWT_SECRET=your-jwt-secret-min-256-bits-change-this-in-production

# Database - THAY ĐỔI theo config của bạn
DATABASE_URL=postgresql+asyncpg://opia:opia_password@localhost:5432/opia

# LLM Providers - Cần API key từ provider
OPENAI_API_KEY=sk-...
# ANTHROPIC_API_KEY=sk-ant-...

# Server
HOST=0.0.0.0
PORT=8000
```

### 2.4 Khởi tạo Database

```bash
# Chạy migrations
alembic upgrade head
```

### 2.5 Chạy Backend Server

```bash
# Development mode
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Hoặc production
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2.6 Verify Backend

```bash
# Kiểm tra health endpoint
curl http://localhost:8000/health
```

---

## 3. Tạo User Admin Đầu Tiên

### Cách 1: Sử dụng Python Script

Tạo file `scripts/create_admin.py` trong backend:

```python
"""Script to create the first admin user."""
import asyncio
import getpass
import sys
from uuid import uuid4

sys.path.insert(0, ".")

from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def create_admin():
    """Create admin user interactively."""
    email = input("Email: ").strip()
    password = getpass.getpass("Password: ")
    full_name = input("Full Name: ").strip()

    if not email or not password or not full_name:
        print("All fields are required!")
        return

    from app.core.database import AsyncSessionLocal
    from app.models.user import User, UserRole
    from sqlalchemy import select

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.email == email))
        existing = result.scalar_one_or_none()

        if existing:
            print(f"User {email} already exists!")
            return

        user = User(
            id=str(uuid4()),
            email=email,
            name=full_name,
            role=UserRole.ADMIN,
            password_hash=pwd_context.hash(password),
            is_active=True,
        )

        session.add(user)
        await session.commit()
        print(f"Admin user '{email}' created successfully!")


if __name__ == "__main__":
    asyncio.run(create_admin())
```

**Chạy script**:
```bash
python scripts/create_admin.py
```

### Cách 2: Sử dụng SQL trực tiếp

**Bước 1**: Tạo password hash bằng Python

```python
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
password_hash = pwd_context.hash("your_password_here")
print(password_hash)
```

**Bước 2**: Chạy SQL trong PostgreSQL

```sql
INSERT INTO users (
    id,
    email,
    name,
    role,
    password_hash,
    language_preference,
    is_active,
    created_at
) VALUES (
    gen_random_uuid()::text,
    'admin@opia.com',
    'Admin User',
    'admin',
    '$2b$12$YOUR_HASH_HERE',  -- Thay bằng hash từ bước 1
    'en',
    true,
    NOW()
);
```

### 3.1 Test Login API

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@opia.com", "password": "your_password"}'
```

**Response mong đợi**:
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

---

## 4. Frontend Setup

### 4.1 Di chuyển và cài đặt

```bash
cd frontend
npm install
```

### 4.2 Tạo file .env

```bash
cp .env.example .env
```

### 4.3 Cấu hình .env

```env
# Required
AUTH_SECRET=your-auth-secret-here-min-32-chars

# Server URLs
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_URL_INTERNAL=http://localhost:3000

# Backend API
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

### 4.4 Chạy Frontend

```bash
# Development mode
npm run dev

# Production build
npm run build
npm run start
```

---

## 5. Chạy và Test

### 5.1 Đăng nhập

1. Mở http://localhost:3000/login
2. Nhập email/password đã tạo
3. Click "Sign in"

### 5.2 Test Chat

1. Sau khi login, trang chủ hiển thị với các gợi ý:
   - "How to fix paper jam?"
   - "C824 error code solution"
   - "Replace toner procedure"
   - "Maintenance tips"

2. Click vào một gợi ý hoặc nhập câu hỏi trực tiếp

### 5.3 Test Documents

1. Truy cập /documents

---

## Troubleshooting

### Lỗi "MissingSecret" khi login

**Nguyên nhân**: AUTH_SECRET chưa được set trong .env

**Giải pháp**:
```env
AUTH_SECRET=your-secure-random-secret-here-at-least-32-characters
```

### Lỗi kết nối Database

**Nguyên nhân**: PostgreSQL chưa chạy hoặc DATABASE_URL sai

**Giải pháp**:
```bash
# Kiểm tra PostgreSQL đang chạy
docker ps
# Hoặc kiểm tra service PostgreSQL
```

### Lỗi CORS

**Nguyên nhân**: Frontend gọi API không đúng port

**Giải pháp**: Kiểm tra `NEXT_PUBLIC_API_URL` trong .env frontend

### Lỗi 401 Unauthorized

**Nguyên nhân**: Token hết hạn hoặc chưa đăng nhập

**Giải pháp**:
1. Kiểm tra token trong localStorage
2. Đăng nhập lại
3. Verify backend đang chạy

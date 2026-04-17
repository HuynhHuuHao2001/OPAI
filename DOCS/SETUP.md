# OPIA - Hướng Dẫn Cài Đặt Từ Đầu

> **QUAN TRỌNG:** Backend sử dụng `config.yaml` tại thư mục gốc dự án (`C:/OPAI/config.yaml`) thay vì file `.env`. Đây là nguồn cấu hình chính.

## Mục lục
1. [Yêu cầu hệ thống](#1-yêu-cầu-hệ-thống)
2. [Backend Setup](#2-backend-setup)
3. [Tạo User Admin đầu tiên](#3-tạo-user-admin-đầu-tiên)
4. [Frontend Setup](#4-frontend-setup)
5. [Chạy và Test](#5-chạy-và-test)
6. [Troubleshooting](#6-troubleshooting)

---

## 1. Yêu cầu hệ thống

| Phần mềm | Phiên bản tối thiểu |
|----------|---------------------|
| Python   | 3.10+              |
| Node.js  | 18+                |
| pnpm     | 8+                 |
| PostgreSQL | 15+              |

### Cài đặt PostgreSQL (Windows)

**Cách 1: Docker (Khuyến nghị)**
```powershell
docker run -d --name opia-postgres `
  -e POSTGRES_USER=opia `
  -e POSTGRES_PASSWORD=opia_password `
  -e POSTGRES_DB=opia `
  -p 5432:5432 `
  postgres:15
```

**Cách 2: Cài trực tiếp**
```powershell
choco install postgresql
```

### Cài đặt pnpm (Windows)
```powershell
npm install -g pnpm
```

---

## 2. Backend Setup

### 2.1 Cài đặt Python dependencies

```bash
cd C:/OPAI/backend

# Tạo virtual environment
python -m venv venv
.\venv\Scripts\activate

# Cài đặt dependencies
pip install -r requirements.txt
```

### 2.2 Cấu hình config.yaml

Backend đọc cấu hình từ `C:/OPAI/config.yaml`. Mở file này và chỉnh sửa các phần sau:

**Thay đổi database URL** (dòng 10-11):
```yaml
database:
  url: "postgresql+asyncpg://opia:opia_password@localhost:5432/opia"
  #                    ↑ Thay đổi theo PostgreSQL của bạn
```

**Đặt JWT secret** (dòng 52):
```yaml
auth:
  jwt_secret: "${JWT_SECRET}"   # Cần đặt biến môi trường JWT_SECRET
```

**Đặt các API keys** (dòng 32, 46):
```yaml
rag:
  embedding_model:
    api_key: "${COHERE_API_KEY}"    # Nếu dùng Cohere
  generation:
    api_key: "${OPENAI_API_KEY}"    # Nếu dùng OpenAI
```

### 2.3 Đặt biến môi trường

Tạo file `.env` tại `C:/OPAI/backend/.env` (hoặc đặt biến trực tiếp trong shell):

```env
# Required - Phải có ít nhất 32 ký tự
SECRET_KEY=your-secret-key-min-256-bits-change-this-in-production
JWT_SECRET=your-jwt-secret-min-256-bits-change-this-in-production

# Database - Thay đổi theo config PostgreSQL của bạn
# DATABASE_URL được đọc từ config.yaml, không cần đặt ở đây

# API Keys (điền key thật của bạn)
OPENAI_API_KEY=sk-...
COHERE_API_KEY=...
```

### 2.4 Khởi tạo Database

Database tables được tạo tự động khi backend khởi động (nhờ `init_db()` trong `main.py`). Tuy nhiên, nếu bạn muốn chạy thủ công:

```bash
# Backend sẽ tự tạo tables khi chạy uvicorn
# Không cần chạy alembic (dự án không dùng alembic)
```

### 2.5 Chạy Backend Server

```bash
cd C:/OPAI/backend
.\venv\Scripts\activate

# Development mode
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2.6 Verify Backend

```bash
curl http://localhost:8000/health
```

**Response mong đợi:**
```json
{"status":"healthy"}
```

---

## 3. Tạo User Admin Đầu Tiên

> **Lưu ý:** Endpoint `/api/v1/auth/register` yêu cầu quyền ADMIN. Bạn cần tạo user admin bằng script Python trực tiếp vào database.

### Script tạo Admin User

Tạo file `C:/OPAI/backend/scripts/create_admin.py`:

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
    name = input("Full Name: ").strip()

    if not email or not password or not name:
        print("All fields are required!")
        return

    from app.core.database import AsyncSessionLocal
    from app.models.user import User, UserRole

    async with AsyncSessionLocal() as session:
        user = User(
            id=str(uuid4()),
            email=email,
            name=name,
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

**Chạy script:**
```bash
cd C:/OPAI/backend
.\venv\Scripts\activate
python scripts/create_admin.py
```

### Test Login API

```bash
curl -X POST http://localhost:8000/api/v1/auth/login `
  -H "Content-Type: application/json" `
  -d '{"email": "admin@example.com", "password": "your_password"}'
```

**Response mong đợi:**
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer"
}
```

---

## 4. Frontend Setup

### 4.1 Cài đặt dependencies

```bash
cd C:/OPAI/frontend
pnpm install
```

### 4.2 Cấu hình .env

```bash
cp .env.example .env
```

Chỉnh sửa `.env`:

```env
# Backend API URL
NEXT_PUBLIC_API_URL=http://localhost:8000

# Frontend URL
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

### 4.3 Chạy Frontend

```bash
cd C:/OPAI/frontend
pnpm run dev
```

### 4.4 Truy cập ứng dụng

Mở trình duyệt: **http://localhost:3000**

> **Lưu ý:** Frontend sử dụng locale routing (`/en/...` và `/ja/...`). Trang login sẽ tự động chuyển hướng đến `/en/login` nếu chưa đăng nhập.

---

## 5. Chạy và Test

### 5.1 Thứ tự khởi động

1. **Start PostgreSQL** (Docker hoặc service)
2. **Start Backend**: `cd C:/OPAI/backend && .\venv\Scripts\activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
3. **Start Frontend**: `cd C:/OPAI/frontend && pnpm run dev`

### 5.2 Đăng nhập

1. Mở http://localhost:3000
2. Được chuyển hướng đến http://localhost:3000/en/login
3. Nhập email/password đã tạo
4. Click "Sign in"

### 5.3 Test Chat

Sau khi đăng nhập, trang chủ hiển thị các gợi ý:
- "How to fix paper jam?"
- "C824 error code solution"
- "Replace toner procedure"
- "Maintenance tips"

---

## 6. Troubleshooting

### Lỗi 422 Unprocessable Entity trên `/api/v1/auth/refresh`

**Nguyên nhân thường gặp:**
1. Database chưa được setup đúng
2. JWT_SECRET chưa được đặt hoặc không khớp

**Kiểm tra:**
```bash
# Verify backend config
curl http://localhost:8000/

# Test login trực tiếp
curl -X POST http://localhost:8000/api/v1/auth/login `
  -H "Content-Type: application/json" `
  -d '{"email": "your@email.com", "password": "your_password"}'
```

### Lỗi 401 Unauthorized trên `/api/v1/auth/me`

**Nguyên nhân:**
1. Access token hết hạn
2. Token bị sai format do lỗi cookie parsing

**Kiểm tra:**
- Mở DevTools > Application > Cookies > localhost
- Kiểm tra `access_token` có giá trị đầy đủ (JWT có dạng `eyJ...xxx.eyJ...yyy.zzz`)

### Lỗi "Table/Relation does not exist"

**Nguyên nhân:** Database tables chưa được tạo.

**Giải pháp:**
1. Kiểm tra `DATABASE_URL` trong `config.yaml` đúng
2. Database `opia` đã được tạo trong PostgreSQL
3. Backend đang chạy và gọi `init_db()` thành công

**Tạo database trong PostgreSQL (Docker):**
```bash
docker exec -it opia-postgres psql -U opia -c "CREATE DATABASE opia;"
```

### Lỗi "Could not resolve userNav.loading"

**Nguyên nhân:** Thiếu message string trong file i18n.

**Giải pháp:** File `messages/en.json` và `messages/ja.json` đã được cập nhật. Chạy lại frontend server.

### Lỗi Redirect Loop trên `/en/login`

**Nguyên nhân:** proxy.ts middleware không nhận diện đường dẫn locale-prefixed.

**Giải pháp:** Đã được fix trong `proxy.ts`. Đảm bảo `NEXT_PUBLIC_APP_URL=http://localhost:3000` trong `.env`.

### Database connection refused

**Nguyên nhân:** PostgreSQL chưa chạy.

**Giải pháp:**
```bash
# Kiểm tra Docker
docker ps | grep opia-postgres

# Hoặc kiểm tra service PostgreSQL
# Windows: Services > postgresql-x64-15
```

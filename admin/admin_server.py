# redpath-admin/admin_server.py
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from datetime import datetime
import hashlib, secrets, os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

# Database
REDPATH_DB_PATH = "../server/redpath.db"
engine = create_engine(f"sqlite:///{REDPATH_DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Templates
templates_dir = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=templates_dir)

# Admin Users
class AdminUser(Base):
    __tablename__ = "admin_users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    is_super_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

# Simple session storage
sessions = {}

def hash_password(password: str) -> str:
    salt = secrets.token_hex(8)
    return f"{salt}${hashlib.sha256((password+salt).encode()).hexdigest()}"

def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, h = stored_hash.split("$")
        return h == hashlib.sha256((password+salt).encode()).hexdigest()
    except:
        return False

def get_admin_user(request: Request, db: Session):
    session_id = request.cookies.get("admin_session")
    if not session_id or session_id not in sessions:
        return None
    user_id = sessions[session_id]
    return db.query(AdminUser).filter(AdminUser.id == user_id).first()

# Import RedPath models
import sys
sys.path.append("../server")
from database import Tenant, TenantUser, Machine
from auth import hash_password as hash_redpath_password, generate_api_key, hash_api_key

# FastAPI app
from contextlib import asynccontextmanager
@asynccontextmanager
async def lifespan(app: FastAPI):
    create_default_admin()
    yield

app = FastAPI(title="RedPath Admin Dashboard", lifespan=lifespan)

# ============================================================
# Routes
# ============================================================

@app.get("/", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    user = db.query(AdminUser).filter(AdminUser.username == username).first()
    if user and verify_password(password, user.password_hash):
        session_id = secrets.token_urlsafe(32)
        sessions[session_id] = user.id
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(key="admin_session", value=session_id, httponly=True)
        return response
    return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials"})

@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("admin_session")
    return response

# Dashboard
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    db = SessionLocal()
    admin_user = get_admin_user(request, db)
    if not admin_user:
        return RedirectResponse(url="/", status_code=303)

    tenants = db.query(Tenant).all()
    tenant_stats = []
    for tenant in tenants:
        users = db.query(TenantUser).filter(TenantUser.tenant_id==tenant.id).all()
        machines = db.query(Machine).filter(Machine.tenant_id==tenant.id).all()
        tenant_stats.append({
            "id": tenant.id,
            "name": tenant.name,
            "slug": tenant.slug,
            "api_key_hash": tenant.api_key_hash[:] if tenant.api_key_hash else "N/A",
            "is_active": tenant.is_active,
            "created_at": tenant.created_at,
            "user_count": len(users),
            "machine_count": len(machines)
        })

    stats = {
        "total_tenants": len(tenants),
        "active_tenants": sum(1 for t in tenants if t.is_active),
        "total_users": db.query(TenantUser).count(),
        "total_endpoints": db.query(Machine).count(),
        "super_admin": admin_user.is_super_admin
    }

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "admin_user": admin_user,
        "stats": stats,
        "tenants": tenant_stats
    })

# Create tenant
@app.post("/api/tenants")
async def create_tenant_api(request: Request, data: dict):
    db = SessionLocal()
    admin_user = get_admin_user(request, db)
    if not admin_user:
        raise HTTPException(status_code=401, detail="Unauthorized")

    existing = db.query(Tenant).filter(Tenant.slug==data["slug"]).first()
    if existing:
        raise HTTPException(status_code=400, detail="Slug already exists")

    raw_api_key = generate_api_key()
    api_key_h = hash_api_key(raw_api_key)

    tenant = Tenant(
        name=data["name"],
        slug=data["slug"],
        api_key_hash=api_key_h,
        is_active=True,
        created_at=datetime.utcnow()
    )
    db.add(tenant)
    db.flush()

    admin_user_redpath = TenantUser(
        tenant_id=tenant.id,
        email=data["admin_email"],
        password_hash=hash_redpath_password(data["admin_password"]),
        display_name=data["admin_email"].split("@")[0],
        role="admin",
        is_active=True,
        created_at=datetime.utcnow()
    )
    db.add(admin_user_redpath)
    db.commit()

    return {
        "id": tenant.id,
        "name": tenant.name,
        "slug": tenant.slug,
        "api_key": raw_api_key,
        "admin_email": data["admin_email"]
    }

# Update tenant
@app.put("/api/tenants/{tenant_id}")
async def update_tenant_api(tenant_id: int, data: dict, request: Request):
    db = SessionLocal()
    admin_user = get_admin_user(request, db)
    if not admin_user:
        raise HTTPException(status_code=401, detail="Unauthorized")

    tenant = db.query(Tenant).filter(Tenant.id==tenant_id).first()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    if "name" in data:
        tenant.name = data["name"]
    if "is_active" in data:
        tenant.is_active = data["is_active"]

    db.commit()
    return {"status": "success"}

# ============================================================
# Default admin
# ============================================================
def create_default_admin():
    db = SessionLocal()
    username = os.getenv("ADMIN_USERNAME")
    password = os.getenv("ADMIN_PASSWORD")

    admin = db.query(AdminUser).filter(AdminUser.username==username).first()
    if not admin:
        admin = AdminUser(
            username=username,
            password_hash=hash_password(password),
            is_super_admin=True
        )
        db.add(admin)
        db.commit()
        print(f"Default admin created: {username}")
    db.close()

# Run
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
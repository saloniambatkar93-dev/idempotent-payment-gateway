from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.config import settings
from app.database import SessionLocal
from app.models import User
from app.routers import admin, auth, health, payments
from app.security import hash_password


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Create the admin account from env variables (if configured and missing).
    if settings.ADMIN_EMAIL and settings.ADMIN_PASSWORD:
        with SessionLocal() as db:
            if not db.scalar(select(User).where(User.email == settings.ADMIN_EMAIL.lower())):
                db.add(User(email=settings.ADMIN_EMAIL.lower(), full_name="Administrator",
                            password_hash=hash_password(settings.ADMIN_PASSWORD), is_admin=True))
                db.commit()
    yield


app = FastAPI(
    title="Idempotent Payment Gateway",
    description="Educational payment simulation that prevents duplicate charges using "
                "idempotency keys, PostgreSQL constraints and Redis caching.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()],
    allow_methods=["*"], allow_headers=["*"],
    expose_headers=["Idempotent-Replayed"],  # lets the browser read this header
)
for r in (health.router, auth.router, payments.router, admin.router):
    app.include_router(r)

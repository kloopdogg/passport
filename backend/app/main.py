import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from .routers import admin_categories, admin_stamps, admin_users, health, manager, me, passport, public_stamps
from .storage import ensure_container


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_container()
    yield


app = FastAPI(title="Passport Program", lifespan=lifespan)

_cors_origins = os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(me.router)
app.include_router(admin_users.router)
app.include_router(admin_categories.router)
app.include_router(admin_stamps.router)
app.include_router(manager.router)
app.include_router(passport.router)
app.include_router(public_stamps.router)

static_dir = Path(__file__).parent.parent / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

# -*- coding: utf-8 -*-
"""矿大升学指导与推免服务平台 · 应用入口。"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import APP_NAME, APP_PORT, APP_VERSION, WEB_DIR
from .db import Base, SessionLocal, engine
from .routers import admin, agent, auth, files, portal, student, teacher
from .seed import seed_all


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    yield


app = FastAPI(title=APP_NAME, version=APP_VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (auth, portal, student, agent, teacher, admin, files):
    app.include_router(router.router)


@app.get("/api/health")
def health():
    return {"ok": True, "app": APP_NAME, "version": APP_VERSION}


app.mount("/assets", StaticFiles(directory=str(WEB_DIR / "assets")), name="assets")


@app.get("/")
def index():
    return FileResponse(str(WEB_DIR / "index.html"))


@app.get("/index.html")
def index_html():
    return FileResponse(str(WEB_DIR / "index.html"))


@app.get("/app.html")
def workspace():
    return FileResponse(str(WEB_DIR / "app.html"))


@app.get("/favicon.ico")
def favicon():
    icon = WEB_DIR / "assets" / "img" / "favicon.svg"
    if icon.exists():
        return FileResponse(str(icon))
    return FileResponse(str(WEB_DIR / "index.html"))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=os.environ.get("APP_HOST", "0.0.0.0"),
                port=int(os.environ.get("APP_PORT", APP_PORT)), reload=False)

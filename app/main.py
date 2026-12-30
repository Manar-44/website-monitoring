from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.dashboard import router as dashboard_router

import asyncio

from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.database import Base, engine
from app.websites import router as websites_router
from app.incidents import router as incidents_router
from app.monitoring import monitoring_loop


@asynccontextmanager
async def lifespan(app: FastAPI):

    Base.metadata.create_all(bind=engine)

    stop_event = asyncio.Event()

    task = asyncio.create_task(
        monitoring_loop(stop_event)
    )

    try:
        yield

    finally:
        stop_event.set()
        await task


app = FastAPI(
    title="Website Monitoring Platform",
    lifespan=lifespan
)

app.include_router(websites_router)
app.include_router(incidents_router)


@app.get("/health")
def health_check():
    return {"status": "healthy"}


app.include_router(dashboard_router)

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static"
)


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(STATIC_DIR / "index.html")
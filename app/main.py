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
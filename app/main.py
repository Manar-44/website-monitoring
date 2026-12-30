from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.database import Base, engine
from app.websites import router as websites_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Website Monitoring Platform",
    lifespan=lifespan
)

app.include_router(websites_router)


@app.get("/health")
def health_check():
    return {"status": "healthy"}
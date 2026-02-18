import os
import contextlib
# Must be set before any tensorflow/deepface import
os.environ["TF_USE_LEGACY_KERAS"] = "1"

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from routers import selfie
from services.warmup import warmup_models
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Load models
    logger.info("Starting model warm-up...")
    warmup_models()
    logger.info("Model warm-up completed. Application is ready.")
    yield
    # Shutdown: Clean up resources (if any)
    logger.info("Shutting down...")


app = FastAPI(
    title="Selfie Validation API",
    description="Face detection, liveness, identity matching, and quality checks using Pinecone",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(selfie.router, prefix="/api/v1", tags=["selfie"])


@app.get("/health")
async def health_check():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

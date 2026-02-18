from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Pinecone
    PINECONE_API_KEY: str
    PINECONE_ENVIRONMENT: str = "us-east-1"
    PINECONE_INDEX_NAME: str = "selfie-embeddings"

    # DeepFace Configuration
    DETECTOR_BACKEND: str = "ssd"          # Options: "ssd", "opencv", "retinaface", "mtcnn"


    # Face detection thresholds
    FACE_CONFIDENCE_THRESHOLD: float = 0.85
    LIVENESS_THRESHOLD: float = 0.75
    IDENTITY_MATCH_THRESHOLD: float = 0.80
    BLUR_THRESHOLD: float = 100.0          # Laplacian variance — below = blurry
    MIN_BRIGHTNESS: float = 50.0           # 0-255 scale
    MAX_BRIGHTNESS: float = 220.0
    MIN_FACE_SIZE_RATIO: float = 0.10      # Face must be at least 10% of image area
    MAX_HEAD_ANGLE_DEGREES: float = 30.0

    # Embedding
    EMBEDDING_MODEL: str = "Facenet512"    # DeepFace model
    EMBEDDING_DIM: int = 512

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()

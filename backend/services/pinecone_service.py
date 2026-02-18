import logging
import uuid
from typing import Optional, List, Tuple

from pinecone import Pinecone, ServerlessSpec
from config import get_settings
from schemas import IdentityMatchResult, ValidationStatus

logger = logging.getLogger(__name__)
settings = get_settings()

# Singleton Pinecone client
_pinecone_client: Optional[Pinecone] = None
_index = None


def _get_pinecone_index():
    """Lazy-init Pinecone client and index."""
    global _pinecone_client, _index

    if _index is not None:
        return _index

    _pinecone_client = Pinecone(api_key=settings.PINECONE_API_KEY)

    # Create index if it doesn't exist
    existing_indexes = [idx.name for idx in _pinecone_client.list_indexes()]
    if settings.PINECONE_INDEX_NAME not in existing_indexes:
        logger.info(f"Creating Pinecone index: {settings.PINECONE_INDEX_NAME}")
        _pinecone_client.create_index(
            name=settings.PINECONE_INDEX_NAME,
            dimension=settings.EMBEDDING_DIM,
            metric="cosine",
            spec=ServerlessSpec(
                cloud="aws",
                region=settings.PINECONE_ENVIRONMENT
            )
        )

    _index = _pinecone_client.Index(settings.PINECONE_INDEX_NAME)
    logger.info(f"Connected to Pinecone index: {settings.PINECONE_INDEX_NAME}")
    return _index


def store_embedding(
    embedding: List[float],
    user_id: str,
    metadata: dict = None
) -> str:
    """
    Store a face embedding in Pinecone.
    Returns the vector ID.
    """
    index = _get_pinecone_index()
    vector_id = str(uuid.uuid4())

    meta = {"user_id": user_id}
    if metadata:
        meta.update(metadata)

    index.upsert(vectors=[{
        "id": vector_id,
        "values": embedding,
        "metadata": meta
    }])

    logger.info(f"Stored embedding for user_id={user_id}, vector_id={vector_id}")
    return vector_id


def match_embedding(
    embedding: List[float],
    top_k: int = 1,
    filter_metadata: dict = None
) -> IdentityMatchResult:
    """
    Query Pinecone for the most similar stored face embedding.
    Returns an IdentityMatchResult.
    """
    index = _get_pinecone_index()

    query_kwargs = {
        "vector": embedding,
        "top_k": top_k,
        "include_metadata": True
    }
    if filter_metadata:
        query_kwargs["filter"] = filter_metadata

    results = index.query(**query_kwargs)
    matches = results.get("matches", [])

    if not matches:
        return IdentityMatchResult(
            matched=False,
            similarity_score=0.0,
            status=ValidationStatus.FAIL,
            message="No matching identity found in database."
        )

    best_match = matches[0]
    score = best_match.get("score", 0.0)
    match_id = best_match.get("id")
    match_metadata = best_match.get("metadata", {})
    matched_user_id = match_metadata.get("user_id")

    if score >= settings.IDENTITY_MATCH_THRESHOLD:
        return IdentityMatchResult(
            matched=True,
            similarity_score=round(score, 4),
            match_id=match_id,
            status=ValidationStatus.PASS,
            message=f"Identity matched (user: {matched_user_id}, score: {score:.2%})."
        )
    else:
        return IdentityMatchResult(
            matched=False,
            similarity_score=round(score, 4),
            match_id=match_id,
            status=ValidationStatus.FAIL,
            message=f"Identity not matched. Best score: {score:.2%} (threshold: {settings.IDENTITY_MATCH_THRESHOLD:.2%})."
        )


def delete_user_embeddings(user_id: str) -> bool:
    """Delete all embeddings for a given user_id."""
    try:
        index = _get_pinecone_index()
        # Pinecone delete by metadata filter (requires paid plan for delete_by_filter)
        # For starter plan, we query first then delete by IDs
        results = index.query(
            vector=[0.0] * settings.EMBEDDING_DIM,
            top_k=100,
            include_metadata=True,
            filter={"user_id": {"$eq": user_id}}
        )
        ids_to_delete = [m["id"] for m in results.get("matches", [])]
        if ids_to_delete:
            index.delete(ids=ids_to_delete)
            logger.info(f"Deleted {len(ids_to_delete)} embedding(s) for user_id={user_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to delete embeddings for user_id={user_id}: {e}")
        return False

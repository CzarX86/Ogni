"""AI feedback endpoints.

Collects user feedback for AI-generated messages and exposes owner-only
curation endpoints. Negative feedback entries are also enqueued for
human review in ``ai_review_queue``.
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from app.services.auth import is_owner, get_current_user
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.services.firebase import firebase_service
from uuid import uuid4

router = APIRouter(prefix="/feedback", tags=["AI Feedback"])


class FeedbackEntry(BaseModel):
    """Data supplied when submitting feedback for an AI response.

    Attributes:
        message_id: The id of the AI message being evaluated.
        content: The AI response text (or summary) the user is rating.
        rating: One of 'like' or 'dislike'.
        tenant_id: Tenant id (overwritten by the authenticated user).
        path: Optional path/route where the message was shown.
        user_comment: Optional user-supplied comment explaining the rating.
    """
    message_id: str
    content: str
    rating: str  # 'like' or 'dislike'
    tenant_id: str
    path: Optional[str] = None
    user_comment: Optional[str] = None


class FeedbackStatusUpdate(BaseModel):
    """Payload used to update curation status for a feedback item.

    Fields:
        status: One of 'pending_curation', 'curated', 'discarded'.
    """
    status: str

@router.post("/")
async def submit_feedback(entry: FeedbackEntry, user = Depends(get_current_user)):
    """
    Submits user feedback for an AI response.

    The authenticated user's tenant id is enforced and the entry is stored in
    the ``chat_feedback`` collection. When a user sends a negative rating
    (``dislike``) an additional review task is enqueued in
    ``ai_review_queue`` for human curation.

    Args:
        entry: Feedback payload supplied by the client.
        user: Authenticated user dict injected by dependency.

    Returns:
        A success dict on successful persistence.

    Raises:
        HTTPException: 500 on unexpected errors while writing to Firestore.
    """
    try:
        feedback_ref = firebase_service.db.collection("chat_feedback")
        data = entry.dict()
        # Enforce tenant from auth token
        data["tenant_id"] = user["uid"]
        data["timestamp"] = datetime.utcnow()
        data["status"] = "pending_curation"  # For the Curator Dashboard
        feedback_id = str(uuid4())
        feedback_ref.document(feedback_id).set(data)

        if (entry.rating or "").strip().lower() == "dislike":
            review_id = str(uuid4())
            firebase_service.db.collection("ai_review_queue").document(review_id).set({
                "id": review_id,
                "feedback_id": feedback_id,
                "tenant_id": user["uid"],
                "message_id": entry.message_id,
                "path": entry.path,
                "status": "open",
                "priority": 2,
                "source": "thumbs_down",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            })
        return {"status": "success", "message": "Feedback submitted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/all")
async def get_all_feedback(
    limit: int = Query(default=50, ge=1, le=500),
    status: Optional[str] = Query(default=None),
    owner: bool = Depends(is_owner)
):
    """
    Retrieves all feedback for the Curator Dashboard.

    This endpoint is restricted to owner users. It performs a bounded
    Firestore scan and applies an in-memory filter for ``status`` to avoid
    composite index requirements.

    Args:
        limit: Maximum number of items to return (capped by implementation).
        status: Optional curation status to filter by.
        owner: Dependency that verifies the current user is an owner.

    Returns:
        A list of feedback dicts.
    """
    if not owner:
        raise HTTPException(status_code=403, detail="Acesso restrito.")
    try:
        # Keep query index-light: filter in memory to avoid composite index requirements.
        fetch_limit = limit * 5 if status else limit
        feedback_ref = firebase_service.db.collection("chat_feedback").order_by("timestamp", direction="DESCENDING").limit(fetch_limit)
        docs = feedback_ref.stream()
        
        results = []
        for doc in docs:
            item = doc.to_dict()
            item["id"] = doc.id
            if status and (item.get("status") or "pending_curation") != status:
                continue
            results.append(item)
            if len(results) >= limit:
                break
            
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/{feedback_id}/status")
async def update_feedback_status(
    feedback_id: str,
    payload: FeedbackStatusUpdate,
    owner: bool = Depends(is_owner),
    user = Depends(get_current_user)
):
    """
    Updates feedback curation status (owner-only).

    Changes the curation status of a feedback item. Only owner users may
    perform this operation.

    Args:
        feedback_id: Id of the feedback document to update.
        payload: ``FeedbackStatusUpdate`` with the new status value.
        owner: Owner check dependency.
        user: Current authenticated user (used to record curator identity).

    Returns:
        A confirmation message on success.
    """
    if not owner:
        raise HTTPException(status_code=403, detail="Acesso restrito.")

    allowed_status = {"pending_curation", "curated", "discarded"}
    status = (payload.status or "").strip().lower()
    if status not in allowed_status:
        raise HTTPException(status_code=400, detail="Status inválido para curadoria.")

    doc_ref = firebase_service.db.collection("chat_feedback").document(feedback_id)
    doc = doc_ref.get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Feedback não encontrado.")

    doc_ref.set(
        {
            "status": status,
            "curated_at": datetime.utcnow(),
            "curated_by": user.get("email") or user.get("uid"),
        },
        merge=True,
    )
    return {"message": "Status de curadoria atualizado com sucesso."}

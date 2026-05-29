"""AI feedback endpoints.

Collects user feedback for AI-generated messages and exposes owner-only
curation endpoints. Negative feedback entries are also enqueued for
human review in ``ai_review_queue``.
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from app.services.auth import is_owner, get_current_user
from app.services.supabase import get_supabase_client
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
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
    the ``chat_feedback`` table. When a user sends a negative rating
    (``dislike``) an additional review task is enqueued in
    ``ai_review_queue`` for human curation.

    Args:
        entry: Feedback payload supplied by the client.
        user: Authenticated user dict injected by dependency.

    Returns:
        A success dict on successful persistence.

    Raises:
        HTTPException: 500 on unexpected errors while writing to database.
    """
    try:
        supabase = get_supabase_client()
        data = entry.model_dump()
        # Enforce tenant from auth token
        data["tenant_id"] = user["uid"]
        data["psychologist_id"] = user["uid"]
        data["timestamp"] = datetime.utcnow().isoformat()
        data["status"] = "pending_curation"  # For the Curator Dashboard
        feedback_id = str(uuid4())
        data["feedback_id"] = feedback_id
        supabase.table("chat_feedback").insert(data).execute()

        if (entry.rating or "").strip().lower() == "dislike":
            review_id = str(uuid4())
            supabase.table("ai_review_queue").insert({
                "review_id": review_id,
                "feedback_id": feedback_id,
                "psychologist_id": user["uid"],
                "message_id": entry.message_id,
                "path": entry.path,
                "status": "open",
                "priority": 2,
                "source": "thumbs_down",
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat(),
            }).execute()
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

    This endpoint is restricted to owner users.

    Args:
        limit: Maximum number of items to return.
        status: Optional curation status to filter by.
        owner: Dependency that verifies the current user is an owner.

    Returns:
        A list of feedback dicts.
    """
    if not owner:
        raise HTTPException(status_code=403, detail="Acesso restrito.")
    try:
        supabase = get_supabase_client()
        query = supabase.table("chat_feedback").select("*").order("created_at", desc=True).limit(limit)

        if status:
            query = query.eq("status", status)

        result = query.execute()
        # Attach id field from the row
        for item in result.data:
            if "feedback_id" in item:
                item["id"] = item["feedback_id"]
            elif "id" not in item:
                item["id"] = str(uuid4())
        return result.data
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

    try:
        supabase = get_supabase_client()
        result = supabase.table("chat_feedback").update({
            "status": status,
            "curated_at": datetime.utcnow().isoformat(),
            "curated_by": user.get("email") or user.get("uid"),
        }).eq("feedback_id", feedback_id).execute()

        if not result.data:
            raise HTTPException(status_code=404, detail="Feedback não encontrado.")
        return {"message": "Status de curadoria atualizado com sucesso."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

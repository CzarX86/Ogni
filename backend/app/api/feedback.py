from fastapi import APIRouter, HTTPException, Depends
from app.services.auth import is_owner
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.services.firebase import firebase_service

router = APIRouter(prefix="/feedback", tags=["AI Feedback"])

class FeedbackEntry(BaseModel):
    message_id: str
    content: str
    rating: str  # 'like' or 'dislike'
    tenant_id: str
    path: Optional[str] = None
    user_comment: Optional[str] = None

@router.post("/")
async def submit_feedback(entry: FeedbackEntry):
    """
    Submits user feedback for an AI response.
    """
    try:
        feedback_ref = firebase_service.db.collection("chat_feedback")
        data = entry.dict()
        data["timestamp"] = datetime.utcnow()
        data["status"] = "pending_curation"  # For the Curator Dashboard
        
        feedback_ref.add(data)
        return {"status": "success", "message": "Feedback submitted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/all")
async def get_all_feedback(limit: int = 50, owner: bool = Depends(is_owner)):
    """
    Retrieves all feedback for the Curator Dashboard.
    """
    if not owner:
        raise HTTPException(status_code=403, detail="Acesso restrito.")
    try:
        feedback_ref = firebase_service.db.collection("chat_feedback").order_by("timestamp", direction="DESCENDING").limit(limit)
        docs = feedback_ref.stream()
        
        results = []
        for doc in docs:
            item = doc.to_dict()
            item["id"] = doc.id
            results.append(item)
            
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

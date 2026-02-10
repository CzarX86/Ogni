from fastapi import APIRouter, HTTPException, Depends
from typing import Optional, List
from pydantic import BaseModel
from app.agents.secretary import RorschSecretary
from app.services.auth import get_current_user

router = APIRouter(prefix="/chat", tags=["chat"])

class ChatRequest(BaseModel):
    message: str
    images: Optional[List[str]] = None
    tenant_id: str = "default-psy-1"
    context: Optional[dict] = None

class ChatResponse(BaseModel):
    response: str
    actions: Optional[List[dict]] = None



@router.post("/", response_model=ChatResponse)
async def chat_interaction(request: ChatRequest, user = Depends(get_current_user)):
    """
    Send a message to the AI Secretary and get a response.
    """
    try:
        from app.api.psychologists import get_settings
        tenant_id = user['uid']
        # Fetch user settings to get preferred model
        settings = await get_settings(tenant_id)
        model_id = settings.get("ai_model")
        
        secretary = RorschSecretary(tenant_id=tenant_id, model_id=model_id)
        
        response_text, actions = await secretary.get_response(request.message, images=request.images)
        
        return ChatResponse(response=str(response_text), actions=actions)
    except Exception as e:
        print(f"Error in chat interaction: {e}")
        raise HTTPException(status_code=500, detail=str(e))

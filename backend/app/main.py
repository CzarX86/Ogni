from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.usage import router as usage_router
from app.api.patients import router as patient_router
from app.api.appointments import router as appointment_router
from app.api.psychologists import router as psychologist_router
from app.api.finance import router as finance_router
from app.api.chat import router as chat_router
from app.api.whatsapp import router as whatsapp_router
from app.api.invitations import router as invitations_router
from app.api.feedback import router as feedback_router

app = FastAPI(title="RorschApp API", version="0.1.0", redirect_slashes=False)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://localhost:4173",
        "https://gestio-digital.web.app",
        "https://gestio-digital.firebaseapp.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



app.include_router(usage_router)
app.include_router(patient_router)
app.include_router(appointment_router)
app.include_router(chat_router)
app.include_router(whatsapp_router)
app.include_router(psychologist_router)
app.include_router(finance_router)
app.include_router(invitations_router)


@app.get("/")
async def root():
    return {"message": "Welcome to RorschApp API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.environ.get("PORT", 8000))
    # Note: reload=True only works if passed as a string "app.main:app"
    # For now, we'll suggest the user use uvicorn --reload if they want automatic restarts
    # or we can change how we run it.
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, reload=True)

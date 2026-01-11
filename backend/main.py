"""
Rad AI - Radiation Detection Consultant
Lightweight Production Version
"""

import os
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

# Import our modules
from knowledge_base import KnowledgeBase
from ai_engine import AIEngine

# Initialize FastAPI
app = FastAPI(
    title="Rad AI",
    description="AI Consultant for Radiation Detection Technology",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
print("\n" + "="*50)
print("       Initializing Rad AI v1.0")
print("="*50 + "\n")

knowledge_base_path = Path(__file__).parent.parent / "knowledge_base"
knowledge_base = KnowledgeBase(knowledge_base_path)
ai_engine = AIEngine()

print("\n" + "="*50)
print("       Rad AI Ready!")
print("="*50 + "\n")

# Pydantic models
class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[ChatMessage]] = []
    user_type: Optional[str] = "engineer"

class ChatResponse(BaseModel):
    response: str
    sources: List[str] = []
    timestamp: str

# Serve frontend
frontend_path = Path(__file__).parent.parent / "frontend"

@app.get("/")
async def root():
    return FileResponse(frontend_path / "index.html")

@app.get("/api")
async def api_info():
    return {"name": "Rad AI", "version": "1.0.0", "status": "running"}

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "knowledge_base": knowledge_base.is_loaded(),
            "ai_engine": ai_engine.is_ready(),
            "materials_count": len(knowledge_base.materials)
        }
    }

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint"""
    try:
        context = knowledge_base.search(request.message)
        
        response, sources = await ai_engine.generate_response(
            query=request.message,
            context=context,
            conversation_history=[msg.dict() for msg in request.conversation_history] if request.conversation_history else [],
            user_type=request.user_type
        )
        
        return ChatResponse(
            response=response,
            sources=sources,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/materials")
async def list_materials():
    return {
        "count": len(knowledge_base.materials),
        "materials": knowledge_base.list_materials()
    }

@app.get("/api/materials/{material_id}")
async def get_material(material_id: str):
    material = knowledge_base.get_material(material_id)
    if not material:
        raise HTTPException(status_code=404, detail=f"Material '{material_id}' not found")
    return material

@app.get("/api/market")
async def get_market_data():
    return knowledge_base.get_market_data()

# Mount static files AFTER API routes
if frontend_path.exists():
    app.mount("/", StaticFiles(directory=str(frontend_path), html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)

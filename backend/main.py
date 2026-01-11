"""
Rad AI - Radiation Detection Consultant
Production-Ready FastAPI Application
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

# Try to import vector store (optional for production)
try:
    from vector_store import VectorStore
    VECTOR_SEARCH_ENABLED = True
except Exception as e:
    print(f"  ⚠ Vector search disabled: {e}")
    VECTOR_SEARCH_ENABLED = False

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

# Initialize vector store (optional)
vector_store = None
if VECTOR_SEARCH_ENABLED:
    try:
        vector_store_path = str(Path(__file__).parent.parent / "data" / "chroma_db")
        vector_store = VectorStore(persist_dir=vector_store_path)
        print("\n  Indexing knowledge base...")
        for mat_id, mat_data in knowledge_base.materials.items():
            vector_store.add_material(mat_id, mat_data)
        if knowledge_base.market_data:
            vector_store.add_market_data(knowledge_base.market_data)
        print(f"  ✓ Indexed {vector_store.get_document_count()} chunks")
    except Exception as e:
        print(f"  ⚠ Vector store error: {e}")
        vector_store = None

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

# API Endpoints
@app.get("/")
async def root():
    return FileResponse(Path(__file__).parent.parent / "frontend" / "index.html")

@app.get("/api")
async def api_info():
    return {
        "name": "Rad AI",
        "version": "1.0.0",
        "status": "running",
        "vector_search": vector_store is not None
    }

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "knowledge_base": knowledge_base.is_loaded(),
            "ai_engine": ai_engine.is_ready(),
            "vector_store": vector_store is not None and vector_store.is_ready() if vector_store else False,
            "materials_count": len(knowledge_base.materials)
        }
    }

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint"""
    try:
        # Get context
        if vector_store and vector_store.is_ready():
            semantic_results = vector_store.search(request.message, n_results=5)
            context = "\n\n".join([r['content'] for r in semantic_results])
        else:
            context = knowledge_base.search(request.message)
        
        # Generate response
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

# Serve static files (frontend)
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/", StaticFiles(directory=str(frontend_path), html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)

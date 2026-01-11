"""
Rad AI - Radiation Detection Consultant
Main FastAPI Application with Vector Search
"""

import os
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

# Import our modules
from knowledge_base import KnowledgeBase
from ai_engine import AIEngine
from vector_store import VectorStore

# Initialize FastAPI
app = FastAPI(
    title="Rad AI",
    description="AI Consultant for Radiation Detection Technology",
    version="0.2.0"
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
print("       Initializing Rad AI v0.2")
print("="*50 + "\n")

knowledge_base_path = Path(__file__).parent.parent / "knowledge_base"
knowledge_base = KnowledgeBase(knowledge_base_path)

# Initialize vector store
vector_store_path = str(Path(__file__).parent.parent / "data" / "chroma_db")
vector_store = VectorStore(persist_dir=vector_store_path)

# Index materials into vector store
print("\n  Indexing knowledge base for semantic search...")
for mat_id, mat_data in knowledge_base.materials.items():
    vector_store.add_material(mat_id, mat_data)
if knowledge_base.market_data:
    vector_store.add_market_data(knowledge_base.market_data)
print(f"  ✓ Indexed {vector_store.get_document_count()} document chunks")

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

class SearchRequest(BaseModel):
    query: str
    n_results: Optional[int] = 5

# API Endpoints
@app.get("/")
async def root():
    return {
        "name": "Rad AI",
        "tagline": "AI Consultant for Radiation Detection Technology",
        "version": "0.2.0",
        "features": ["Semantic Search", "Voice Input/Output", "12+ Materials"],
        "endpoints": {
            "chat": "POST /api/chat",
            "search": "POST /api/search",
            "materials": "GET /api/materials",
            "health": "GET /api/health"
        }
    }

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "knowledge_base": knowledge_base.is_loaded(),
            "ai_engine": ai_engine.is_ready(),
            "vector_store": vector_store.is_ready(),
            "materials_count": len(knowledge_base.materials),
            "vector_documents": vector_store.get_document_count()
        }
    }

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint with semantic search"""
    try:
        # 1. Semantic search for relevant context
        semantic_results = vector_store.search(request.message, n_results=8)
        
        # 2. Also get keyword-based context (backup)
        keyword_context = knowledge_base.search(request.message)
        
        # 3. Combine contexts
        semantic_context = "\n\n".join([
            f"[Relevance: {r['relevance']:.2f}] {r['content']}" 
            for r in semantic_results
        ])
        
        combined_context = f"""=== SEMANTIC SEARCH RESULTS ===
{semantic_context}

=== KEYWORD SEARCH RESULTS ===
{keyword_context}"""
        
        # 4. Generate response using AI
        response, sources = await ai_engine.generate_response(
            query=request.message,
            context=combined_context,
            conversation_history=[msg.dict() for msg in request.conversation_history] if request.conversation_history else [],
            user_type=request.user_type
        )
        
        # 5. Add semantic sources
        semantic_sources = list(set([r['metadata'].get('name', 'Unknown') for r in semantic_results if r['relevance'] > 0.3]))
        all_sources = list(set(sources + semantic_sources))
        
        return ChatResponse(
            response=response,
            sources=all_sources[:5],  # Limit to 5 sources
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/search")
async def semantic_search(request: SearchRequest):
    """Direct semantic search endpoint"""
    results = vector_store.search(request.query, n_results=request.n_results)
    return {
        "query": request.query,
        "results": results,
        "count": len(results)
    }

@app.get("/api/materials")
async def list_materials():
    """List all materials"""
    return {
        "count": len(knowledge_base.materials),
        "materials": knowledge_base.list_materials()
    }

@app.get("/api/materials/{material_id}")
async def get_material(material_id: str):
    """Get specific material"""
    material = knowledge_base.get_material(material_id)
    if not material:
        raise HTTPException(status_code=404, detail=f"Material '{material_id}' not found")
    return material

@app.get("/api/market")
async def get_market_data():
    """Get market data"""
    return knowledge_base.get_market_data()

@app.post("/api/reindex")
async def reindex_vectors():
    """Reindex all documents (admin endpoint)"""
    vector_store.clear()
    for mat_id, mat_data in knowledge_base.materials.items():
        vector_store.add_material(mat_id, mat_data)
    if knowledge_base.market_data:
        vector_store.add_market_data(knowledge_base.market_data)
    return {
        "status": "reindexed",
        "document_count": vector_store.get_document_count()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

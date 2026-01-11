"""
Rad AI - Production Deployment
"""

import os
import json
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from anthropic import Anthropic

# Initialize FastAPI
app = FastAPI(
    title="Rad AI",
    description="AI Consultant for Radiation Detection Technology",
    version="1.0.0"
)

# CORS - Allow all for now (restrict in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Get API key from environment
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
if ANTHROPIC_API_KEY:
    client = Anthropic(api_key=ANTHROPIC_API_KEY)
    print("✓ Anthropic client initialized")
else:
    client = None
    print("⚠ ANTHROPIC_API_KEY not set")

# Load knowledge base from embedded data
KNOWLEDGE_BASE = {}

def load_knowledge_base():
    """Load knowledge base from JSON files or embedded data"""
    global KNOWLEDGE_BASE
    
    kb_path = Path(__file__).parent / "knowledge_base"
    if kb_path.exists():
        materials_path = kb_path / "materials"
        if materials_path.exists():
            for f in materials_path.glob("*.json"):
                with open(f, 'r') as file:
                    data = json.load(file)
                    KNOWLEDGE_BASE[data.get('id', f.stem)] = data
                    print(f"  ✓ Loaded: {f.name}")
    
    print(f"✓ Knowledge base: {len(KNOWLEDGE_BASE)} materials")

load_knowledge_base()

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

# Simple keyword search
def search_knowledge(query: str) -> str:
    query_lower = query.lower()
    results = []
    
    for mat_id, mat_data in KNOWLEDGE_BASE.items():
        mat_name = mat_data.get('name', '').lower()
        mat_str = json.dumps(mat_data).lower()
        
        # Check if query terms match
        query_terms = query_lower.split()
        if any(term in mat_str for term in query_terms):
            results.append(f"=== {mat_data.get('name', mat_id)} ===\n{json.dumps(mat_data, indent=2)}")
    
    return "\n\n".join(results[:3]) if results else "General radiation detection query."

# System prompt
def get_system_prompt(user_type: str) -> str:
    base = """You are Rad AI, an expert consultant for radiation detection technology.
You have deep knowledge of semiconductor detectors (CZT, CdTe, Si, GaAs, HgI2, TlBr, perovskites),
scintillators (NaI, CsI, LYSO, BGO, BaF2, plastic), crystal growth methods, and applications.
Be accurate, cite specific numbers when available, and provide practical recommendations."""
    
    additions = {
        "scientist": "\nProvide detailed technical explanations with physics principles.",
        "engineer": "\nProvide practical design recommendations and specifications.",
        "executive": "\nProvide concise summaries focused on business implications.",
        "marketing": "\nProvide clear value propositions and market insights."
    }
    return base + additions.get(user_type, additions["engineer"])

# API Routes
@app.get("/")
async def root():
    return {"name": "Rad AI", "version": "1.0.0", "status": "running"}

@app.get("/api/health")
async def health():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "ai_engine": client is not None,
            "materials_count": len(KNOWLEDGE_BASE)
        }
    }

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not client:
        return ChatResponse(
            response="AI engine not configured. Please set ANTHROPIC_API_KEY.",
            sources=[],
            timestamp=datetime.now().isoformat()
        )
    
    try:
        context = search_knowledge(request.message)
        
        messages = []
        if request.conversation_history:
            for msg in request.conversation_history[-10:]:
                messages.append({"role": msg.role, "content": msg.content})
        
        messages.append({
            "role": "user",
            "content": f"Context:\n{context}\n\nQuestion: {request.message}"
        })
        
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=2048,
            system=get_system_prompt(request.user_type),
            messages=messages
        )
        
        return ChatResponse(
            response=response.content[0].text,
            sources=["Knowledge Base"],
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/materials")
async def list_materials():
    return {
        "count": len(KNOWLEDGE_BASE),
        "materials": [
            {"id": k, "name": v.get("name"), "category": v.get("category")}
            for k, v in KNOWLEDGE_BASE.items()
        ]
    }

# Serve static frontend files
static_path = Path(__file__).parent / "static"
if static_path.exists():
    app.mount("/", StaticFiles(directory=str(static_path), html=True), name="static")

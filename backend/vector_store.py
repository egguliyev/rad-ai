"""
Vector Store Module for Rad AI
Semantic search using ChromaDB
"""

import json
import chromadb
from chromadb.utils import embedding_functions
from pathlib import Path
from typing import List, Dict, Any

class VectorStore:
    def __init__(self, persist_dir: str = "./chroma_db"):
        """Initialize ChromaDB with sentence transformers"""
        print("  Initializing Vector Store...")
        
        # Use sentence-transformers for embeddings (runs locally, free!)
        self.embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"  # Fast and good quality
        )
        
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(path=persist_dir)
        
        # Create or get collection
        self.collection = self.client.get_or_create_collection(
            name="rad_ai_knowledge",
            embedding_function=self.embedding_fn,
            metadata={"description": "Radiation detection knowledge base"}
        )
        
        self._initialized = True
        print(f"  ✓ Vector Store ready ({self.collection.count()} documents)")
    
    def is_ready(self) -> bool:
        return self._initialized
    
    def add_material(self, material_id: str, material_data: Dict[str, Any]):
        """Add a material to the vector store"""
        documents = []
        metadatas = []
        ids = []
        
        name = material_data.get('name', material_id)
        category = material_data.get('category', 'unknown')
        
        # Create searchable text chunks from different parts of the material
        
        # 1. Overview chunk
        overview = f"{name} ({material_data.get('formula', '')}) is a {category} detector material."
        if 'description' in material_data:
            overview += f" {material_data['description']}"
        documents.append(overview)
        metadatas.append({"material_id": material_id, "chunk_type": "overview", "name": name})
        ids.append(f"{material_id}_overview")
        
        # 2. Properties chunk
        if 'properties' in material_data:
            props = material_data['properties']
            props_text = f"{name} properties: "
            props_text += ", ".join([f"{k}: {v}" for k, v in props.items()])
            documents.append(props_text)
            metadatas.append({"material_id": material_id, "chunk_type": "properties", "name": name})
            ids.append(f"{material_id}_properties")
        
        # 3. Advantages chunk
        if 'advantages' in material_data:
            adv = material_data['advantages']
            if isinstance(adv, list):
                adv_text = f"Advantages of {name}: " + "; ".join(adv)
                documents.append(adv_text)
                metadatas.append({"material_id": material_id, "chunk_type": "advantages", "name": name})
                ids.append(f"{material_id}_advantages")
        
        # 4. Disadvantages chunk
        if 'disadvantages' in material_data:
            dis = material_data['disadvantages']
            if isinstance(dis, list):
                dis_text = f"Disadvantages and limitations of {name}: " + "; ".join(dis)
                documents.append(dis_text)
                metadatas.append({"material_id": material_id, "chunk_type": "disadvantages", "name": name})
                ids.append(f"{material_id}_disadvantages")
        
        # 5. Applications chunk
        if 'applications' in material_data:
            apps = material_data['applications']
            if isinstance(apps, list):
                apps_text = f"{name} is used for: " + "; ".join(apps)
                documents.append(apps_text)
                metadatas.append({"material_id": material_id, "chunk_type": "applications", "name": name})
                ids.append(f"{material_id}_applications")
            elif isinstance(apps, dict):
                for app_type, app_list in apps.items():
                    if isinstance(app_list, list):
                        apps_text = f"{name} {app_type}: " + "; ".join(app_list)
                        documents.append(apps_text)
                        metadatas.append({"material_id": material_id, "chunk_type": f"applications_{app_type}", "name": name})
                        ids.append(f"{material_id}_applications_{app_type}")
        
        # 6. Crystal growth chunk
        if 'crystal_growth' in material_data:
            growth = material_data['crystal_growth']
            if isinstance(growth, dict):
                growth_text = f"Crystal growth methods for {name}: " + json.dumps(growth)
                documents.append(growth_text)
                metadatas.append({"material_id": material_id, "chunk_type": "crystal_growth", "name": name})
                ids.append(f"{material_id}_crystal_growth")
        
        # 7. Manufacturers chunk
        if 'manufacturers' in material_data:
            mfrs = material_data['manufacturers']
            if isinstance(mfrs, list):
                mfr_names = [m.get('name', '') for m in mfrs if isinstance(m, dict)]
                mfr_text = f"Manufacturers and suppliers of {name}: " + ", ".join(mfr_names)
                documents.append(mfr_text)
                metadatas.append({"material_id": material_id, "chunk_type": "manufacturers", "name": name})
                ids.append(f"{material_id}_manufacturers")
        
        # 8. Safety chunk (if exists)
        if 'safety' in material_data:
            safety = material_data['safety']
            safety_text = f"Safety information for {name}: " + json.dumps(safety)
            documents.append(safety_text)
            metadatas.append({"material_id": material_id, "chunk_type": "safety", "name": name})
            ids.append(f"{material_id}_safety")
        
        # 9. For perovskites - add common types
        if 'common_types' in material_data:
            for type_id, type_data in material_data['common_types'].items():
                type_text = f"{type_data.get('name', type_id)}: {json.dumps(type_data)}"
                documents.append(type_text)
                metadatas.append({"material_id": material_id, "chunk_type": f"variant_{type_id}", "name": name})
                ids.append(f"{material_id}_{type_id}")
        
        # 10. For crystal growth guide - add methods
        if 'methods' in material_data:
            for method_id, method_data in material_data['methods'].items():
                method_text = f"Crystal growth method {method_data.get('name', method_id)}: {json.dumps(method_data)}"
                documents.append(method_text)
                metadatas.append({"material_id": material_id, "chunk_type": f"method_{method_id}", "name": name})
                ids.append(f"{material_id}_{method_id}")
        
        # Add to collection (upsert to avoid duplicates)
        if documents:
            self.collection.upsert(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
    
    def add_market_data(self, market_data: Dict[str, Any]):
        """Add market data to vector store"""
        documents = []
        metadatas = []
        ids = []
        
        # Global market overview
        if 'global_market' in market_data:
            gm = market_data['global_market']
            doc = f"Global radiation detector market is ${gm.get('total_size_billion_usd', 'N/A')} billion "
            doc += f"with {gm.get('cagr_percent', 'N/A')}% CAGR. "
            if 'segments' in gm:
                doc += "Market segments: " + json.dumps(gm['segments'])
            documents.append(doc)
            metadatas.append({"type": "market", "chunk_type": "overview"})
            ids.append("market_overview")
        
        # PCCT market
        if 'pcct_market' in market_data:
            pcct = market_data['pcct_market']
            doc = f"Photon Counting CT (PCCT) market: current size ${pcct.get('current_size_million_usd', 'N/A')} million, "
            doc += f"projected to reach ${pcct.get('projected_2030_billion_usd', 'N/A')} billion by 2030 "
            doc += f"with {pcct.get('cagr_percent', 'N/A')}% CAGR."
            documents.append(doc)
            metadatas.append({"type": "market", "chunk_type": "pcct"})
            ids.append("market_pcct")
        
        # Key players
        if 'key_players' in market_data:
            players = market_data['key_players']
            doc = f"Key industry players: {json.dumps(players)}"
            documents.append(doc)
            metadatas.append({"type": "market", "chunk_type": "players"})
            ids.append("market_players")
        
        # Trends
        if 'trends' in market_data:
            doc = f"Market trends in radiation detection: " + "; ".join(market_data['trends'])
            documents.append(doc)
            metadatas.append({"type": "market", "chunk_type": "trends"})
            ids.append("market_trends")
        
        if documents:
            self.collection.upsert(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
    
    def search(self, query: str, n_results: int = 5) -> List[Dict]:
        """
        Semantic search for relevant content
        Returns list of relevant documents with metadata
        """
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            include=["documents", "metadatas", "distances"]
        )
        
        # Format results
        formatted = []
        if results and results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                formatted.append({
                    "content": doc,
                    "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                    "relevance": 1 - (results['distances'][0][i] if results['distances'] else 0)  # Convert distance to similarity
                })
        
        return formatted
    
    def get_document_count(self) -> int:
        """Get total number of documents in the store"""
        return self.collection.count()
    
    def clear(self):
        """Clear all documents (for reindexing)"""
        self.client.delete_collection("rad_ai_knowledge")
        self.collection = self.client.create_collection(
            name="rad_ai_knowledge",
            embedding_function=self.embedding_fn
        )

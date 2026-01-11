"""
Knowledge Base Module for Rad AI
Handles loading and searching domain knowledge
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any

class KnowledgeBase:
    def __init__(self, base_path: Path):
        self.base_path = base_path
        self.materials: Dict[str, Any] = {}
        self.market_data: Dict[str, Any] = {}
        self._loaded = False
        self._load_all()
    
    def _load_all(self):
        """Load all knowledge base files"""
        try:
            # Load materials
            materials_path = self.base_path / "materials"
            if materials_path.exists():
                for file in materials_path.glob("*.json"):
                    with open(file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        material_id = data.get('id', file.stem.lower())
                        self.materials[material_id] = data
                        print(f"  ✓ Loaded: {file.name}")
            
            # Load market data
            market_path = self.base_path / "market" / "market_overview.json"
            if market_path.exists():
                with open(market_path, 'r', encoding='utf-8') as f:
                    self.market_data = json.load(f)
                    print(f"  ✓ Loaded: market_overview.json")
            
            self._loaded = True
            print(f"\n✓ Knowledge Base Ready: {len(self.materials)} materials loaded")
            
        except Exception as e:
            print(f"✗ Error loading knowledge base: {e}")
            self._loaded = False
    
    def is_loaded(self) -> bool:
        return self._loaded
    
    def list_materials(self) -> List[Dict]:
        """Return list of all materials with basic info"""
        return [
            {
                "id": mat_id,
                "name": data.get("name"),
                "formula": data.get("formula"),
                "category": data.get("category")
            }
            for mat_id, data in self.materials.items()
        ]
    
    def get_material(self, material_id: str) -> Optional[Dict]:
        """Get full material data by ID"""
        if material_id.lower() in self.materials:
            return self.materials[material_id.lower()]
        for key, data in self.materials.items():
            if key.lower() == material_id.lower():
                return data
        return None
    
    def get_market_data(self) -> Dict:
        """Get market overview"""
        return self.market_data
    
    def search(self, query: str) -> str:
        """
        Search knowledge base and return relevant context
        Enhanced keyword-based search
        """
        query_lower = query.lower()
        context_parts = []
        
        # Material keyword mapping - EXPANDED
        material_keywords = {
            'czt': ['czt', 'cdznte', 'cadmium zinc telluride', 'czts', 'cd0.9zn0.1te'],
            'cdte': ['cdte', 'cadmium telluride'],
            'silicon': ['silicon', ' si ', 'si-based', 'edge-on silicon'],
            'gaas': ['gaas', 'gallium arsenide'],
            'hgi2': ['hgi2', 'mercuric iodide', 'mercury iodide', 'hgi'],
            'tlbr': ['tlbr', 'thallium bromide'],
            'perovskite': ['perovskite', 'cspbbr3', 'mapbi3', 'mapbbr3', 'fapbi3', 'halide perovskite', 'lead halide', 'cs2agbibr6'],
            'lyso': ['lyso', 'lutetium', 'lu2sio5'],
            'csi': ['csi', 'cesium iodide', 'csi(tl)', 'csi(na)'],
            'nai': ['nai', 'sodium iodide', 'nai(tl)'],
            'scintillators': ['scintillator', 'bgo', 'bismuth germanate'],
            'crystal_growth': ['crystal growth', 'thm', 'bridgman', 'czochralski', 'float zone', 'pvt', 'traveling heater']
        }
        
        # Find matching materials
        for mat_id, keywords in material_keywords.items():
            if any(kw in query_lower for kw in keywords):
                if mat_id in self.materials:
                    mat = self.materials[mat_id]
                    context_parts.append(f"=== MATERIAL: {mat.get('name', mat_id)} ===\n{json.dumps(mat, indent=2)}")
        
        # Check for market/business queries
        market_keywords = ['market', 'share', 'industry', 'player', 'manufacturer', 'company', 
                          'cost', 'price', 'trend', 'growth', 'competitor', 'vendor', 'supplier',
                          'commercial', 'business', 'revenue']
        if any(kw in query_lower for kw in market_keywords):
            if self.market_data:
                context_parts.append(f"=== MARKET DATA ===\n{json.dumps(self.market_data, indent=2)}")
        
        # Check for application-specific queries
        app_keywords = {
            'ct': ['ct', 'computed tomography', 'pcct', 'photon counting', 'spectral ct'],
            'ndt': ['ndt', 'non-destructive', 'industrial', 'inspection', 'radiography'],
            'spect': ['spect', 'single photon', 'gamma camera'],
            'pet': ['pet', 'positron', 'tof-pet', 'time of flight'],
            'security': ['security', 'baggage', 'screening', 'airport', 'cargo'],
            'xray': ['x-ray', 'xray', 'radiography', 'imaging']
        }
        
        for app, keywords in app_keywords.items():
            if any(kw in query_lower for kw in keywords):
                for mat_id, mat in self.materials.items():
                    apps = mat.get('applications', [])
                    if isinstance(apps, list):
                        if any(any(kw in str(a).lower() for kw in keywords) for a in apps):
                            mat_name = mat.get('name', mat_id)
                            if mat_name not in str(context_parts):
                                context_parts.append(f"Material suitable for {app.upper()}: {mat_name}")
                    elif isinstance(apps, dict):
                        apps_str = json.dumps(apps).lower()
                        if any(kw in apps_str for kw in keywords):
                            mat_name = mat.get('name', mat_id)
                            if mat_name not in str(context_parts):
                                context_parts.append(f"Material suitable for {app.upper()}: {mat_name}")
        
        # Crystal growth queries
        growth_keywords = ['grow', 'crystal', 'thm', 'bridgman', 'czochralski', 'growth method', 
                          'float zone', 'pvt', 'vapor transport', 'solution growth']
        if any(kw in query_lower for kw in growth_keywords):
            if 'crystal_growth' in self.materials:
                context_parts.append(f"=== CRYSTAL GROWTH METHODS ===\n{json.dumps(self.materials['crystal_growth'], indent=2)}")
            for mat_id, mat in self.materials.items():
                if 'crystal_growth' in mat and mat_id != 'crystal_growth':
                    context_parts.append(
                        f"Crystal growth for {mat.get('name', mat_id)}: {json.dumps(mat['crystal_growth'], indent=2)}"
                    )
        
        # Comparison queries
        if 'compar' in query_lower or ' vs ' in query_lower or 'versus' in query_lower or 'difference' in query_lower:
            for mat_id, mat in self.materials.items():
                if mat.get('category') == 'semiconductor' or mat.get('category') == 'scintillator':
                    context_parts.append(f"=== {mat.get('name', mat_id)} ===\n{json.dumps(mat, indent=2)}")
        
        # New/emerging technology queries
        emerging_keywords = ['new', 'emerging', 'novel', 'latest', 'recent', 'future', 'promising', 'research']
        if any(kw in query_lower for kw in emerging_keywords):
            if 'perovskite' in self.materials:
                context_parts.append(f"=== EMERGING: Perovskite ===\n{json.dumps(self.materials['perovskite'], indent=2)}")
        
        # Safety queries
        safety_keywords = ['safe', 'toxic', 'hazard', 'danger', 'handling', 'health']
        if any(kw in query_lower for kw in safety_keywords):
            for mat_id, mat in self.materials.items():
                if 'safety' in mat:
                    context_parts.append(f"Safety info for {mat.get('name', mat_id)}: {json.dumps(mat['safety'], indent=2)}")
        
        # Default: provide overview if no specific match
        if not context_parts:
            materials_list = ", ".join([m.get('name', 'Unknown') for m in self.materials.values() if m.get('category') in ['semiconductor', 'scintillator']])
            context_parts.append(f"Available detector materials in knowledge base: {materials_list}")
            if self.market_data:
                total_market = self.market_data.get('global_market', {}).get('total_size_billion_usd', 'N/A')
                context_parts.append(f"Global radiation detector market: ${total_market} billion")
        
        return "\n\n".join(context_parts)

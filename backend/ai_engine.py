"""
AI Engine for Rad AI
Handles interaction with Claude API
"""

import os
from typing import List, Tuple
from anthropic import Anthropic

class AIEngine:
    def __init__(self):
        self.client = None
        self._ready = False
        self._initialize()
    
    def _initialize(self):
        """Initialize the Anthropic client"""
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if api_key:
            self.client = Anthropic(api_key=api_key)
            self._ready = True
            print("✓ AI Engine initialized with Claude")
        else:
            print("✗ ANTHROPIC_API_KEY not found - AI features disabled")
    
    def is_ready(self) -> bool:
        return self._ready
    
    def _get_system_prompt(self, user_type: str) -> str:
        """Generate system prompt based on user type"""
        
        base_prompt = """You are Rad AI, an expert consultant for radiation detection technology. 

You have deep expertise in:
- Semiconductor detector materials: CdTe, CZT (CdZnTe), Silicon, GaAs, HgI₂, TlBr
- Scintillator materials: CsI(Tl), NaI(Tl), LYSO, BGO
- Crystal growth methods: THM, Bridgman, Czochralski, Float-zone
- Detector physics: charge transport, weighting potential, small pixel effect, polarization
- Applications: medical CT, SPECT, PET, NDT, security scanning
- Market trends and key industry players

Guidelines:
- Be accurate and cite specific numbers when available from the context
- If uncertain, say so clearly
- Use clear structure with headers and bullet points when helpful
- Provide practical, actionable recommendations
- Compare options when relevant to help with decision-making
"""
        
        user_additions = {
            "scientist": """
The user is a scientist/researcher. Provide:
- Detailed technical explanations with physics principles
- Equations and formulas when relevant
- References to scientific mechanisms
- Quantitative data and specifications
- Discussion of fundamental limitations
""",
            "engineer": """
The user is an engineer. Provide:
- Practical design recommendations
- Specific specifications and parameters
- Trade-off analyses for design decisions
- Supplier and component recommendations
- Implementation considerations
""",
            "executive": """
The user is a business executive. Provide:
- Concise, high-level summaries
- Market and business implications
- Strategic recommendations
- Cost and ROI considerations
- Competitive landscape insights
Keep responses focused and decision-oriented.
""",
            "marketing": """
The user is in marketing/sales. Provide:
- Clear value propositions
- Competitive differentiators
- Market positioning insights
- Customer-friendly explanations
- Key selling points
"""
        }
        
        return base_prompt + user_additions.get(user_type, user_additions["engineer"])
    
    async def generate_response(
        self,
        query: str,
        context: str,
        conversation_history: List[dict] = None,
        user_type: str = "engineer"
    ) -> Tuple[str, List[str]]:
        """
        Generate a response using Claude
        Returns: (response_text, list_of_sources)
        """
        
        if not self._ready:
            return "AI Engine not initialized. Please check your ANTHROPIC_API_KEY.", []
        
        # Build messages
        messages = []
        
        # Add conversation history (last 10 messages)
        if conversation_history:
            for msg in conversation_history[-10:]:
                messages.append({
                    "role": msg.get("role", "user"),
                    "content": msg.get("content", "")
                })
        
        # Build user message with context
        user_message = f"""Here is relevant information from the knowledge base:

{context}

---

User Question: {query}

Please provide a helpful, accurate response based on the context above and your expertise in radiation detection technology."""
        
        messages.append({
            "role": "user",
            "content": user_message
        })
        
        try:
            # Call Claude API
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2048,
                system=self._get_system_prompt(user_type),
                messages=messages
            )
            
            response_text = response.content[0].text
            
            # Identify sources used
            sources = []
            if "MATERIAL:" in context or "material" in context.lower():
                sources.append("Materials Database")
            if "MARKET" in context:
                sources.append("Market Analysis Data")
            if "crystal_growth" in context.lower():
                sources.append("Crystal Growth Reference")
            
            return response_text, sources
            
        except Exception as e:
            error_msg = f"Error generating response: {str(e)}"
            print(f"✗ {error_msg}")
            return error_msg, []

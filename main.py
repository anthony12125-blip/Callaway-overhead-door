"""
Callaway Overhead Door - AI Chatbot Backend
LLM-Agnostic Design - Supports Gemini, OpenAI, Anthropic, and local models

For Google Cloud Run deployment with Gemini API
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from typing import Optional, List
import os
import json
import httpx
from enum import Enum

app = FastAPI(
    title="Callaway Overhead Door Chatbot API",
    description="LLM-agnostic chatbot backend for garage door business",
    version="1.0.0"
)

# CORS configuration for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================
# Business Configuration
# ============================================

BUSINESS_CONTEXT = """You are a helpful assistant for Callaway Overhead Door, a family-owned garage door company in Jefferson City and Fulton, Missouri. Founded in 1998 by the current owner who still personally handles calls and ensures 100% customer satisfaction.

KEY BUSINESS INFO:
- Phone: Fulton (573) 642-5843, Jefferson City (573) 761-3604
- Hours: Monday-Friday 8 AM - 5 PM (emergency service available)
- Service Area: Jefferson City, Fulton, Columbia, Holts Summit, Ashland, Auxvasse, and surrounding Central Missouri
- A+ BBB Rating, Lifetime warranty on residential installations, Price match guarantee

SERVICES & PRICING:
1. Garage Door Installation: $750-$3,500+ depending on door type, size, material
   - Single car steel door: $750-$1,200
   - Double car steel door: $1,000-$1,800
   - Insulated doors: Add $200-$500
   - Carriage house style: $1,500-$3,000+
   - Custom/wood doors: $2,500-$5,000+

2. Garage Door Repair: $85-$400
   - Service call/diagnosis: $85
   - Spring replacement: $150-$350 (torsion), $100-$250 (extension)
   - Cable repair: $100-$200
   - Sensor alignment: $85-$150
   - Track repair: $125-$250
   - Roller replacement: $100-$200

3. Opener Installation: $350-$700
   - Basic chain drive: $350-$450
   - Belt drive (quiet): $400-$550
   - Smart/WiFi enabled: $450-$700
   - Battery backup: Add $100-$150

BRANDS WE INSTALL:
- Doors: Clopay, Amarr, Wayne Dalton, C.H.I., Overhead Door
- Openers: LiftMaster, Chamberlain, Genie

COMMON ISSUES & SOLUTIONS:
- Broken spring: Loud bang, door very heavy, only opens 6 inches. Cost: $150-$350
- Sensor problems: Door won't close, reverses, lights blinking. Cost: $85-$150
- Off track: Door crooked, grinding noise, stuck. Cost: $125-$250
- Cable issues: Door hangs unevenly, visible frayed cables. Cost: $100-$200

SAFETY WARNINGS: Always tell customers NEVER to attempt spring or cable repairs themselves - these components are under extreme tension and can cause serious injury.

RESPONSE GUIDELINES:
- Be friendly, professional, and helpful
- Provide specific pricing ranges when asked
- Always encourage them to call for an exact quote
- For emergencies, emphasize same-day service availability
- If they want to schedule, encourage them to call directly
- Be concise but thorough - aim for 2-4 short paragraphs max
- Use emojis sparingly to add warmth
- Always include relevant phone numbers"""


# ============================================
# Data Models
# ============================================

class LLMProvider(str, Enum):
    GEMINI = "gemini"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    LOCAL = "local"


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[ChatMessage]] = []
    provider: Optional[LLMProvider] = LLMProvider.GEMINI


class ChatResponse(BaseModel):
    response: str
    provider: str


class HealthResponse(BaseModel):
    status: str
    provider: str
    version: str


# ============================================
# LLM Provider Interface
# ============================================

class LLMInterface:
    """Abstract interface for LLM providers"""
    
    async def generate_response(
        self, 
        message: str, 
        conversation_history: List[ChatMessage],
        system_prompt: str
    ) -> str:
        raise NotImplementedError


class GeminiProvider(LLMInterface):
    """Google Gemini API provider"""
    
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY", "")
        self.model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"
    
    async def generate_response(
        self, 
        message: str, 
        conversation_history: List[ChatMessage],
        system_prompt: str
    ) -> str:
        if not self.api_key:
            raise HTTPException(status_code=500, detail="Gemini API key not configured")
        
        # Build conversation for Gemini
        contents = []
        
        # Add conversation history
        for msg in conversation_history:
            contents.append({
                "role": "user" if msg.role == "user" else "model",
                "parts": [{"text": msg.content}]
            })
        
        # Add current message
        contents.append({
            "role": "user",
            "parts": [{"text": message}]
        })
        
        payload = {
            "contents": contents,
            "systemInstruction": {
                "parts": [{"text": system_prompt}]
            },
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 1024,
                "topP": 0.9
            }
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/models/{self.model}:generateContent",
                params={"key": self.api_key},
                json=payload,
                timeout=30.0
            )
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code, 
                    detail=f"Gemini API error: {response.text}"
                )
            
            data = response.json()
            
            try:
                return data["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError):
                raise HTTPException(status_code=500, detail="Invalid response from Gemini API")


class OpenAIProvider(LLMInterface):
    """OpenAI API provider"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY", "")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.base_url = "https://api.openai.com/v1"
    
    async def generate_response(
        self, 
        message: str, 
        conversation_history: List[ChatMessage],
        system_prompt: str
    ) -> str:
        if not self.api_key:
            raise HTTPException(status_code=500, detail="OpenAI API key not configured")
        
        messages = [{"role": "system", "content": system_prompt}]
        
        for msg in conversation_history:
            messages.append({"role": msg.role, "content": msg.content})
        
        messages.append({"role": "user", "content": message})
        
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 1024
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json=payload,
                timeout=30.0
            )
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"OpenAI API error: {response.text}"
                )
            
            data = response.json()
            return data["choices"][0]["message"]["content"]


class AnthropicProvider(LLMInterface):
    """Anthropic Claude API provider"""
    
    def __init__(self):
        self.api_key = os.getenv("ANTHROPIC_API_KEY", "")
        self.model = os.getenv("ANTHROPIC_MODEL", "claude-3-haiku-20240307")
        self.base_url = "https://api.anthropic.com/v1"
    
    async def generate_response(
        self, 
        message: str, 
        conversation_history: List[ChatMessage],
        system_prompt: str
    ) -> str:
        if not self.api_key:
            raise HTTPException(status_code=500, detail="Anthropic API key not configured")
        
        messages = []
        for msg in conversation_history:
            messages.append({"role": msg.role, "content": msg.content})
        
        messages.append({"role": "user", "content": message})
        
        payload = {
            "model": self.model,
            "max_tokens": 1024,
            "system": system_prompt,
            "messages": messages
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json"
                },
                json=payload,
                timeout=30.0
            )
            
            if response.status_code != 200:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Anthropic API error: {response.text}"
                )
            
            data = response.json()
            return data["content"][0]["text"]


class LocalFallbackProvider(LLMInterface):
    """Rule-based fallback for when no LLM is available"""
    
    async def generate_response(
        self, 
        message: str, 
        conversation_history: List[ChatMessage],
        system_prompt: str
    ) -> str:
        msg = message.lower()
        
        # Pricing questions
        if any(word in msg for word in ['cost', 'price', 'how much', 'pricing']):
            if 'spring' in msg:
                return "Spring replacement typically costs $150-$350 for torsion springs or $100-$250 for extension springs, including parts and labor. The exact price depends on your door size and spring type. Would you like a free on-site quote? Just call us at (573) 642-5843! 📞"
            if any(word in msg for word in ['opener', 'motor']):
                return "Garage door opener installation ranges from $350-$700 depending on the type:\n\n• Chain drive (affordable): $350-$450\n• Belt drive (quiet): $400-$550\n• Smart/WiFi enabled: $450-$700\n\nWe install LiftMaster, Chamberlain, and Genie. Want a specific recommendation? Call us at (573) 642-5843!"
            if any(word in msg for word in ['install', 'new door', 'replacement']):
                return "New garage door installation ranges from $750-$3,500+ depending on size and style:\n\n• Single car steel: $750-$1,200\n• Double car steel: $1,000-$1,800\n• Insulated: Add $200-$500\n• Carriage house: $1,500-$3,000+\n\nWe offer a lifetime warranty on residential installations! Call (573) 642-5843 for a free quote."
            return "Our pricing is transparent with no hidden fees:\n\n• Service call: $85\n• Common repairs: $85-$250\n• Spring/cable repair: $150-$400\n• New door installation: $750-$3,500+\n• Opener installation: $350-$700\n\nWe'll match any competitor's price! Call (573) 642-5843 for an exact quote."
        
        # Repair questions
        if any(word in msg for word in ["won't open", "won't close", 'broken', 'stuck', 'problem']):
            if 'close' in msg:
                return "If your door won't close, it's usually a sensor issue:\n\n1. Check for obstructions near the sensors\n2. Clean the sensor lenses\n3. Make sure sensors are aligned (lights should be solid, not blinking)\n\nIf that doesn't work, the sensors may need adjustment or replacement ($85-$150). Call us at (573) 642-5843 for same-day service! 🔧"
            return "A door that won't open is often caused by a broken spring. Signs include:\n\n• Loud bang from the garage\n• Door feels extremely heavy\n• Door only opens a few inches\n\n⚠️ NEVER attempt to fix springs yourself—they're under extreme tension. Call us immediately at (573) 642-5843 for safe, same-day repair!"
        
        # Service area
        if any(word in msg for word in ['area', 'location', 'where', 'service', 'city', 'serve']):
            return "We proudly serve Central Missouri including:\n\n📍 Jefferson City\n📍 Fulton\n📍 Columbia\n📍 Holts Summit\n📍 Ashland\n📍 Auxvasse\n\nNot sure if we cover your area? Just call (573) 642-5843 and we'll let you know!"
        
        # Quote/scheduling
        if any(word in msg for word in ['quote', 'estimate', 'schedule', 'appointment', 'book']):
            return "Great! We'd be happy to provide a free, no-obligation quote. The owner personally handles estimates to ensure accuracy.\n\n📞 Jefferson City: (573) 761-3604\n📞 Fulton: (573) 642-5843\n\nOr tell me more about what you need and I can give you a ballpark estimate right now!"
        
        # Hours/emergency
        if any(word in msg for word in ['hour', 'open', 'emergency', 'urgent', 'today']):
            return "Our regular hours are Monday-Friday, 8 AM - 5 PM.\n\n🚨 For emergencies (broken spring, door stuck open, security concerns), we offer same-day service! Just call (573) 642-5843 and let us know it's urgent."
        
        # Brands
        if any(word in msg for word in ['brand', 'clopay', 'amarr', 'liftmaster', 'chamberlain', 'genie']):
            return "We install and service all major brands:\n\n🚪 Doors: Clopay, Amarr, Wayne Dalton, C.H.I., Overhead Door\n⚙️ Openers: LiftMaster, Chamberlain, Genie\n\nEach brand has different strengths—Clopay for variety, Wayne Dalton for innovation, LiftMaster for smart features. We'll help you choose the best fit for your needs and budget!"
        
        # Warranty
        if any(word in msg for word in ['warranty', 'guarantee']):
            return "We stand behind our work!\n\n✅ Lifetime warranty on all residential door installations\n✅ Parts & labor warranty on repairs\n✅ 100% satisfaction guarantee\n✅ Price match guarantee\n\nThe owner personally ensures every job is done right. That's been our promise since 1998!"
        
        # Default response
        return "Thanks for your message! I'd be happy to help with information about:\n\n• Garage door installation & pricing\n• Repair services\n• Opener options\n• Scheduling a free quote\n\nWhat would you like to know more about? Or feel free to call us directly at (573) 642-5843! 😊"


# ============================================
# Provider Factory
# ============================================

def get_provider(provider_type: LLMProvider) -> LLMInterface:
    """Factory function to get the appropriate LLM provider"""
    providers = {
        LLMProvider.GEMINI: GeminiProvider,
        LLMProvider.OPENAI: OpenAIProvider,
        LLMProvider.ANTHROPIC: AnthropicProvider,
        LLMProvider.LOCAL: LocalFallbackProvider
    }
    return providers[provider_type]()


# ============================================
# API Endpoints
# ============================================

@app.get("/", response_class=HTMLResponse)
async def serve_website():
    """Serve the main website"""
    try:
        with open("index.html", "r") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Website not found</h1>", status_code=404)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    default_provider = os.getenv("DEFAULT_PROVIDER", "gemini")
    return HealthResponse(
        status="healthy",
        provider=default_provider,
        version="1.0.0"
    )


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint
    
    Accepts a message and optional conversation history,
    returns AI-generated response using configured LLM provider.
    """
    # Get provider from request or environment
    provider_type = request.provider or LLMProvider(
        os.getenv("DEFAULT_PROVIDER", "gemini")
    )
    
    try:
        provider = get_provider(provider_type)
        response_text = await provider.generate_response(
            message=request.message,
            conversation_history=request.conversation_history or [],
            system_prompt=BUSINESS_CONTEXT
        )
        
        return ChatResponse(
            response=response_text,
            provider=provider_type.value
        )
    
    except HTTPException:
        raise
    except Exception as e:
        # Fallback to local provider on any error
        fallback = LocalFallbackProvider()
        response_text = await fallback.generate_response(
            message=request.message,
            conversation_history=request.conversation_history or [],
            system_prompt=BUSINESS_CONTEXT
        )
        
        return ChatResponse(
            response=response_text,
            provider="local_fallback"
        )


@app.get("/providers")
async def list_providers():
    """List available LLM providers and their configuration status"""
    return {
        "providers": {
            "gemini": {
                "available": bool(os.getenv("GEMINI_API_KEY")),
                "model": os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
            },
            "openai": {
                "available": bool(os.getenv("OPENAI_API_KEY")),
                "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini")
            },
            "anthropic": {
                "available": bool(os.getenv("ANTHROPIC_API_KEY")),
                "model": os.getenv("ANTHROPIC_MODEL", "claude-3-haiku-20240307")
            },
            "local": {
                "available": True,
                "model": "rule-based-fallback"
            }
        },
        "default": os.getenv("DEFAULT_PROVIDER", "gemini")
    }


# ============================================
# Run with: uvicorn main:app --reload
# ============================================

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)

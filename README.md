# Callaway Overhead Door - AI Chatbot Demo

A polished, production-ready website with an LLM-agnostic AI chatbot for a garage door service company.

## 🎯 Overview

This demo includes:
- **Redesigned Website** - Modern, responsive design with all recommended improvements
- **AI Chatbot** - LLM-agnostic architecture supporting Gemini, OpenAI, Anthropic, or local fallback
- **Industry-Accurate Data** - Real pricing ranges and technical information for garage door services

## 📁 Project Structure

```
callaway-demo/
├── frontend/
│   └── index.html          # Complete website with embedded chatbot
├── backend/
│   ├── main.py             # FastAPI backend (LLM-agnostic)
│   ├── requirements.txt    # Python dependencies
│   └── Dockerfile          # Cloud Run deployment
└── README.md               # This file
```

## 🚀 Quick Start

### Option 1: Static Demo (No Backend Required)

The frontend includes a rule-based fallback chatbot that works without any backend:

```bash
cd frontend
python -m http.server 8000
# Open http://localhost:8000
```

### Option 2: With LLM Backend (Full AI)

1. **Start the backend:**
```bash
cd backend
pip install -r requirements.txt
export GEMINI_API_KEY="your-api-key-here"
python main.py
```

2. **Update the frontend to use the backend:**

In `frontend/index.html`, modify the `getAIResponse` function to call your backend:

```javascript
async function getAIResponse(userMessage) {
    const response = await fetch('http://localhost:8080/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            message: userMessage,
            provider: 'gemini'
        })
    });
    const data = await response.json();
    return data.response;
}
```

## ☁️ Cloud Run Deployment

### Prerequisites
- Google Cloud account with billing enabled
- `gcloud` CLI installed and configured
- Gemini API key (get it from [Google AI Studio](https://aistudio.google.com/))

### Deploy Steps

```bash
# 1. Navigate to backend directory
cd backend

# 2. Build and push to Container Registry
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/callaway-chatbot

# 3. Deploy to Cloud Run
gcloud run deploy callaway-chatbot \
  --image gcr.io/YOUR_PROJECT_ID/callaway-chatbot \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars="GEMINI_API_KEY=your-key-here,DEFAULT_PROVIDER=gemini"

# 4. Get your service URL
gcloud run services describe callaway-chatbot --region us-central1 --format='value(status.url)'
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Google Gemini API key | Required for Gemini |
| `OPENAI_API_KEY` | OpenAI API key | Required for OpenAI |
| `ANTHROPIC_API_KEY` | Anthropic API key | Required for Anthropic |
| `DEFAULT_PROVIDER` | Default LLM provider | `gemini` |
| `GEMINI_MODEL` | Gemini model name | `gemini-1.5-flash` |
| `OPENAI_MODEL` | OpenAI model name | `gpt-4o-mini` |
| `ANTHROPIC_MODEL` | Anthropic model name | `claude-3-haiku-20240307` |
| `PORT` | Server port | `8080` |

## 🔌 API Endpoints

### `POST /chat`
Main chat endpoint.

**Request:**
```json
{
  "message": "How much does a new garage door cost?",
  "provider": "gemini",
  "conversation_history": []
}
```

**Response:**
```json
{
  "response": "New garage door installation ranges from $750-$3,500+...",
  "provider": "gemini"
}
```

### `GET /providers`
List available providers and their configuration status.

### `GET /health`
Health check endpoint.

## 🎨 Website Features

### Improvements Made
- ✅ Fixed duplicate content
- ✅ Added comprehensive service descriptions
- ✅ Real industry pricing data
- ✅ Customer testimonials
- ✅ FAQ section
- ✅ Service area information
- ✅ Trust indicators (BBB rating, warranty, etc.)
- ✅ Modern, responsive design
- ✅ Smooth animations
- ✅ Mobile-friendly layout
- ✅ Integrated AI chatbot

### Chatbot Capabilities
- 💰 Pricing inquiries (installation, repair, openers)
- 🔧 Troubleshooting help (springs, sensors, tracks)
- 📍 Service area questions
- 📅 Quote/scheduling requests
- 🏷️ Brand information
- ⏰ Hours and emergency service
- 📜 Warranty details

## 🔄 Switching LLM Providers

The backend is designed to be LLM-agnostic. To switch providers:

1. **Via API request:** Include `"provider": "openai"` in your request
2. **Via environment:** Set `DEFAULT_PROVIDER=anthropic`
3. **Fallback:** If no API keys are configured, uses rule-based local responses

### Provider Comparison

| Provider | Pros | Cons |
|----------|------|------|
| **Gemini** | Free tier, fast, good quality | Google account required |
| **OpenAI** | Best quality, widely used | Paid only |
| **Anthropic** | Excellent reasoning | Paid only |
| **Local** | No API needed, always works | Rule-based only |

## 💡 Customization

### Updating Business Information

Edit the `BUSINESS_CONTEXT` variable in `backend/main.py` to update:
- Phone numbers
- Service areas
- Pricing
- Hours
- Services offered

### Styling the Website

All styles are in the `<style>` tag in `frontend/index.html`. Key CSS variables:

```css
:root {
    --primary: #1a1a2e;      /* Dark blue */
    --secondary: #16213e;     /* Navy */
    --accent: #e94560;        /* Red/coral */
    --gold: #d4a373;          /* Gold accent */
}
```

## 📊 Industry Data Sources

Pricing and technical information sourced from:
- NerdWallet 2025 Garage Door Guide
- HomeWyse Cost Calculator
- This Old House Pricing Guide
- Precision Door Cost Analysis
- Industry standard repair catalogs

## 🛡️ Security Notes

- Never commit API keys to version control
- Use Cloud Run secrets or environment variables for production
- Configure CORS appropriately for your domain
- Consider rate limiting for production deployment

## 📝 License

Demo project - modify and use as needed for your own projects.

---

Built with ❤️ for garage door businesses everywhere.

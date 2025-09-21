from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Travel Alert System", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Travel Alert System API", "status": "running"}

@app.get("/api/v1/countries/country-info")
async def get_country_info():
    """Get country information for the frontend app."""
    return {
        "name": "Japan",
        "welcome": [
            {
                "icon": "🎌",
                "title": "Welcome to Japan!",
                "message": "Konnichiwa! Your travel companion is ready to help."
            },
            {
                "icon": "🏮",
                "title": "Cultural Experience",
                "message": "Discover the rich traditions and modern innovations of Japan."
            }
        ],
        "transport": [
            "IC cards work on all trains and subways",
            "Follow blue signs for domestic, red for international",
            "Shinkansen (bullet train) requires reserved seats for long distances",
            "Taxis are expensive but very reliable and clean"
        ],
        "culture": [
            "Remove shoes when entering homes and some restaurants",
            "Bowing is customary - a slight nod is perfectly acceptable",
            "Keep voices low on public transportation",
            "Cash is still king - many places don't accept cards"
        ],
        "language": [
            {
                "native": "こんにちは (Konnichiwa)",
                "meaning": "Hello (formal greeting)"
            },
            {
                "native": "ありがとうございます (Arigatou gozaimasu)",
                "meaning": "Thank you very much"
            },
            {
                "native": "すみません (Sumimasen)",
                "meaning": "Excuse me / I'm sorry"
            },
            {
                "native": "英語を話せますか？ (Eigo wo hanasemasu ka?)",
                "meaning": "Do you speak English?"
            }
        ]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

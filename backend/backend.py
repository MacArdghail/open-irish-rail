from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import httpx
import xmltodict

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

NITTER_INSTANCES = [
    "https://nitter.privacyredirect.com/IrishRail/rss",
    "https://nitter.net/IrishRail/rss",
    "https://nitter.poast.org/IrishRail/rss",
    "https://nitter.space/IrishRail/rss",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:115.0) Gecko/20100101 Firefox/115.0",
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}

@app.get("/health")
async def health():
    return {"ok": True}

@app.get("/feed")
async def feed():
    async with httpx.AsyncClient() as client:
        for url in NITTER_INSTANCES:
            try:
                resp = await client.get(url, headers=HEADERS, timeout=8.0, follow_redirects=True)
                resp.raise_for_status()
                xml_text = resp.text

                if "not yet whitelisted" in xml_text.lower():
                    continue
                
                parsed = xmltodict.parse(xml_text)
                items = parsed.get("rss", {}).get("channel", {}).get("item", [])
                
                if isinstance(items, dict):
                    items = [items]
                
                if not items:
                    continue
                
                return {
                    "items": [
                        {
                            "title": item.get("title", ""),
                            "link": item.get("link", ""),
                            "pubDate": item.get("pubDate", ""),
                            "description": item.get("description", ""),
                        }
                        for item in items
                    ]
                }
            
            except Exception as err:
                print(f"Nitter instance failed ({url}): {err}")
                continue
        
        raise HTTPException(status_code=502, detail="Could not fetch feed from any Nitter instance")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3000)
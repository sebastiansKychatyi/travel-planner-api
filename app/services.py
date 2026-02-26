import httpx

ARTIC_BASE_URL = "https://api.artic.edu/api/v1/artworks"


async def get_artwork(artwork_id: int):
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{ARTIC_BASE_URL}/{artwork_id}")
    if response.status_code == 200:
        return response.json().get("data")
    return False

"""Quick end-to-end test of generate_manuscript_video."""
import asyncio, os, sys, json
sys.path.insert(0, os.path.dirname(__file__))

from config import settings

async def main():
    pid = "ac39a213-1f91-4050-abe0-2c4f2e0762a0"  # 3 scenes with scripts
    print(f"Testing generate_manuscript_video on {pid}", flush=True)
    
    from services.visual_generation_service import generate_manuscript_video
    result = await generate_manuscript_video(pid)
    
    print(f"Result: {result}", flush=True)
    if result and os.path.exists(result):
        print(f"Video size: {os.path.getsize(result)} bytes - PASS", flush=True)
    else:
        print("FAIL - no video produced", flush=True)
    
    sp = settings.PROJECTS_DIR / pid / "processing_status.json"
    if sp.exists():
        print(f"Status: {json.load(open(sp))}", flush=True)

asyncio.run(main())

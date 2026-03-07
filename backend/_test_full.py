"""Run the actual generate_manuscript_video entry point."""
import asyncio, os, sys, traceback, json
sys.path.insert(0, os.path.dirname(__file__))
sys.stdout.reconfigure(line_buffering=True)

from config import settings

async def main():
    pid = "ac39a213-1f91-4050-abe0-2c4f2e0762a0"
    print(f"Running generate_manuscript_video({pid})...", flush=True)
    
    from services.visual_generation_service import generate_manuscript_video
    result = await generate_manuscript_video(pid)
    
    if result and os.path.exists(result):
        size = os.path.getsize(result)
        print(f"RESULT: {result}", flush=True)
        print(f"SIZE: {size} bytes", flush=True)
        print("STATUS: PASS", flush=True)
    else:
        print(f"RESULT: {result}", flush=True)
        print("STATUS: FAIL", flush=True)
    
    sp = settings.PROJECTS_DIR / pid / "processing_status.json"
    if sp.exists():
        with open(sp) as f:
            status = json.load(f)
        print(f"Processing status: {json.dumps(status)}", flush=True)

if __name__ == "__main__":
    asyncio.run(main())

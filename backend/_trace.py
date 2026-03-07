"""Step-by-step trace of manuscript video generation."""
import asyncio, os, sys, traceback
sys.path.insert(0, os.path.dirname(__file__))
sys.stdout.reconfigure(line_buffering=True)

from config import settings

async def main():
    pid = "ac39a213-1f91-4050-abe0-2c4f2e0762a0"
    print("1. Importing...", flush=True)
    from services.visual_generation_service import (
        generate_scene_image, _extract_key_point, _assemble_video,
    )
    from services.manuscript_service import load_pipeline, pipeline_exists
    from services.timeline_service import load_timeline
    from services.openai_service import generate_tts

    print("2. Loading pipeline...", flush=True)
    pipeline = load_pipeline(pid)
    timeline = load_timeline(pid)
    print(f"   {len(timeline.scenes)} scenes", flush=True)

    output_dir = str(settings.UPLOADS_DIR / pid / "generated")
    os.makedirs(output_dir, exist_ok=True)

    # Step 1: Images
    print("3. Generating images...", flush=True)
    colors = ["accent", "accent2", "accent3"]
    scene_data = []
    for i, scene in enumerate(timeline.scenes):
        print(f"   Image {i+1}/{len(timeline.scenes)}...", flush=True)
        img_path = generate_scene_image(
            i, scene.label, scene.narration_script or "",
            _extract_key_point(scene), output_dir, scene.scene_id,
            colors[i % len(colors)],
        )
        scene_data.append({
            "scene": scene,
            "image_path": img_path,
            "audio_path": None,
            "duration": scene.duration or 10.0,
        })
        print(f"   Done: {os.path.basename(img_path)}", flush=True)

    # Step 2: TTS
    print("4. Generating TTS audio...", flush=True)
    for j, sd in enumerate(scene_data):
        script = sd["scene"].narration_script or ""
        if not script.strip():
            print(f"   Scene {j+1}: no script, skipping", flush=True)
            continue
        try:
            audio_path = os.path.join(output_dir, f"{sd['scene'].scene_id}_audio.mp3")
            print(f"   Scene {j+1}: TTS starting ({len(script)} chars)...", flush=True)
            await generate_tts(text=script, output_path=audio_path, voice="alloy")
            sd["audio_path"] = audio_path
            print(f"   Scene {j+1}: TTS done ({os.path.getsize(audio_path)} bytes)", flush=True)
        except Exception as e:
            traceback.print_exc()
            print(f"   Scene {j+1}: TTS FAILED: {e}", flush=True)

    # Step 3: Assembly
    print("5. Assembling video...", flush=True)
    try:
        video_path = _assemble_video(pid, scene_data, output_dir)
        if video_path and os.path.exists(video_path):
            print(f"   Assembly PASS: {os.path.getsize(video_path)} bytes", flush=True)
        else:
            print(f"   Assembly FAIL: returned {video_path}", flush=True)
    except Exception as e:
        traceback.print_exc()
        print(f"   Assembly FAIL: {e}", flush=True)

    # Step 4: Post-assembly (what _generate_manuscript_video_inner does after assembly)
    if video_path:
        print("6. Updating timeline with generated paths...", flush=True)
        try:
            from models.timeline import ImageOverlay, Position, Size, AudioTrack, Clip
            for sd in scene_data:
                scene = sd["scene"]
                if sd["image_path"]:
                    scene.image_overlays = [ImageOverlay(
                        file_path=sd["image_path"],
                        start_time=scene.start_time,
                        end_time=scene.end_time,
                        position=Position(x=0.5, y=0.5),
                        size=Size(width=1.0, height=1.0),
                        opacity=1.0,
                    )]
                if sd["audio_path"]:
                    scene.audio_tracks = [AudioTrack(
                        file_path=sd["audio_path"],
                        start_time=0.0,
                        end_time=sd["duration"],
                        volume=1.0,
                        audio_type="voiceover",
                    )]
                scene.clips = [Clip(
                    source_file=video_path,
                    source_start=scene.start_time,
                    source_end=scene.end_time,
                    timeline_start=scene.start_time,
                    timeline_end=scene.end_time,
                )]
            print("   Timeline update PASS", flush=True)
        except Exception as e:
            traceback.print_exc()
            print(f"   Timeline update FAIL: {e}", flush=True)

    print("7. All done!", flush=True)

if __name__ == "__main__":
    asyncio.run(main())

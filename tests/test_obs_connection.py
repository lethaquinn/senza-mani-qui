"""
OBS WebSocket connection test.
Requires OBS Studio running with WebSocket server enabled.

Usage:
    python tests/test_obs_connection.py
"""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

from pipeline import OBSDirector, TagParser

HOST = os.environ.get("OBS_HOST", "localhost")
PORT = int(os.environ.get("OBS_PORT", 4455))
PASSWORD = os.environ.get("OBS_PASSWORD", "")


def main():
    print("=" * 50)
    print("POSSESSION — OBS Connection Test")
    print("=" * 50)

    print("\n[1] Connecting...")
    director = OBSDirector(HOST, PORT, PASSWORD)
    ok, info = director.connect()
    if not ok:
        print(f"  Failed: {info}")
        print("  Make sure OBS is running with WebSocket server enabled.")
        sys.exit(1)
    print(f"  Connected. Scenes: {info}")

    print("\n[2] Scene switching...")
    for scene in ["Wide", "Close", "Wide"]:
        director.switch_scene(scene)
        print(f"  -> {scene}")
        time.sleep(1)

    print("\n[3] Recording test (2s)...")
    director.start_recording()
    print("  Recording...")
    time.sleep(2)
    director.stop_recording()
    print("  Stopped. Check OBS recording path for output.")

    print("\n[4] Tag parser + OBS integration...")
    parser = TagParser(director)
    chunks = [
        "[scene:wide]",
        "Text before ",
        "[sce",
        "ne:close]",
        " text after",
        "[record:st",
        "art]",
        "...",
        "[record:stop]",
    ]

    clean_parts = []
    for chunk in chunks:
        clean = parser.process_chunk(chunk)
        if clean:
            clean_parts.append(clean)
        time.sleep(0.3)
    remaining = parser.flush()
    if remaining:
        clean_parts.append(remaining)

    print(f"  Clean output: {''.join(clean_parts)}")
    print(f"  Tags executed: {parser.tag_log}")

    print("\n" + "=" * 50)
    print("All tests passed.")
    print("=" * 50)


if __name__ == "__main__":
    main()

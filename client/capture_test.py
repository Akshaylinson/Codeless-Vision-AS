from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from pathlib import Path

import requests


def main() -> int:
    parser = argparse.ArgumentParser(description="Send an image to the capture API.")
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--image", required=True, help="Path to a JPEG, PNG, or WEBP image.")
    parser.add_argument("--open-browser", action="store_true", help="Open the demo page in a browser.")
    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.exists():
        print(f"Image not found: {image_path}", file=sys.stderr)
        return 1

    if args.open_browser:
        webbrowser.open(f"{args.base_url}/")

    with image_path.open("rb") as handle:
        response = requests.post(
            f"{args.base_url}/api/v1/capture",
            files={"image": (image_path.name, handle)},
            data={"request_id": image_path.stem},
            timeout=120,
        )

    response.raise_for_status()
    payload = response.json()
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


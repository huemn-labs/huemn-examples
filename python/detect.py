import asyncio
import os
import sys
import uuid
from pathlib import Path

from huemn import HuemnClient, HuemnError

SIGN_UP_URL = "https://platform.huemn.com/?entry=signup&utm_source=github&utm_medium=examples&utm_campaign=huemn-examples"
USAGE = "usage: python detect.py PHOTO\nUse a photo of yourself or of someone who gave you permission."


async def main(photo):
    api_key = os.environ.get("HUEMN_API_KEY")
    if not api_key:
        sys.exit(f"Set HUEMN_API_KEY. Create a key at {SIGN_UP_URL}")
    async with HuemnClient(api_key) as client:
        image = await client.prepare_image(Path(photo).read_bytes(), "detect")
        result = await client.detect(image, attributes="all", idempotency_key=str(uuid.uuid4()))
    print(f"request {result['requestId']}: {len(result['faces'])} face(s)")
    for number, face in enumerate(result["faces"], start=1):
        box = face["boundingBox"]
        quality = face.get("quality", {}).get("class", "n/a")
        print(
            f"  face {number}: confidence {face['confidence']:.3f}, quality {quality}, "
            f"box left={box['left']:.3f} top={box['top']:.3f} width={box['width']:.3f} height={box['height']:.3f}"
        )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(USAGE)
    try:
        asyncio.run(main(sys.argv[1]))
    except HuemnError as error:
        sys.exit(f"Huemn error: status={error.status} code={error.code} reason={error.reason} request_id={error.request_id}")

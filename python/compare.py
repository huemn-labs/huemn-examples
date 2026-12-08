import asyncio
import os
import sys
import uuid
from pathlib import Path

from huemn import HuemnClient, HuemnError

SIGN_UP_URL = "https://platform.huemn.com/?entry=signup&utm_source=github&utm_medium=examples&utm_campaign=huemn-examples"
USAGE = (
    "usage: python compare.py PHOTO_A PHOTO_B\n"
    "Each photo must show exactly one face. Use photos of yourself or of people who gave you permission."
)


async def main(photo_a, photo_b):
    api_key = os.environ.get("HUEMN_API_KEY")
    if not api_key:
        sys.exit(f"Set HUEMN_API_KEY. Create a key at {SIGN_UP_URL}")
    async with HuemnClient(api_key) as client:
        source = await client.prepare_image(Path(photo_a).read_bytes(), "compare")
        target = await client.prepare_image(Path(photo_b).read_bytes(), "compare")
        result = await client.compare(source, target, "default", idempotency_key=str(uuid.uuid4()))
    verdict = "above" if result["match"] else "below"
    print(f"request {result['requestId']}: score {result['score']:.4f} is {verdict} the threshold {result['threshold']}")
    print("A score above the threshold means the faces are similar. It is not proof of identity.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(USAGE)
    try:
        asyncio.run(main(sys.argv[1], sys.argv[2]))
    except HuemnError as error:
        sys.exit(f"Huemn error: status={error.status} code={error.code} reason={error.reason} request_id={error.request_id}")

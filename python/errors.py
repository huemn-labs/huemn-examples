import asyncio
import os
import sys
import uuid
from pathlib import Path

from huemn import HuemnAdmissionReplay, HuemnClient, HuemnError

SIGN_UP_URL = "https://platform.huemn.com/?entry=signup&utm_source=github&utm_medium=examples&utm_campaign=huemn-examples"
USAGE = (
    "usage: python errors.py ONE_FACE_PHOTO OTHER_PHOTO\n"
    "OTHER_PHOTO should show no face (for example a landscape) or several faces, to trigger a 422.\n"
    "Use photos of yourself or of people who gave you permission."
)
WELL_FORMED_INVALID_KEY = "hmn_live_" + "0" * 43
MAX_ATTEMPTS = 4


def explain(error):
    if error.status == 401:
        return "The API key is missing, revoked or wrong. Create a new key in the platform."
    if error.status == 402 and error.code == "INSUFFICIENT_CREDITS":
        return "The organization is out of credits. Buy credits in the platform, then retry."
    if error.status == 403:
        return "The key lacks the scope for this operation."
    if error.status == 422 and error.code == "SINGLE_FACE_REQUIRED":
        return f"Each image must contain exactly one face (reason: {error.reason})."
    if error.retryable:
        return "Temporary overload. Back off and retry with the same idempotency key."
    return "Keep the request ID for support."


def describe(label, error):
    print(f"{label}: status={error.status} code={error.code} reason={error.reason} request_id={error.request_id}")
    print(f"  -> {explain(error)}")


async def with_retry(call):
    idempotency_key = str(uuid.uuid4())
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return await call(idempotency_key)
        except HuemnAdmissionReplay as replay:
            print(f"  an earlier attempt with this key was already admitted (state {replay.admission['state']})")
            return None
        except HuemnError as error:
            if not error.retryable or attempt == MAX_ATTEMPTS:
                raise
            delay = error.retry_after if error.retry_after is not None else 2**attempt
            print(f"  attempt {attempt} got {error.status} {error.code}; retrying in {delay} s with the same key")
            await asyncio.sleep(delay)


async def main(one_face_photo, other_photo):
    api_key = os.environ.get("HUEMN_API_KEY")
    if not api_key:
        sys.exit(f"Set HUEMN_API_KEY. Create a key at {SIGN_UP_URL}")

    async with HuemnClient(WELL_FORMED_INVALID_KEY) as bad_client:
        try:
            image = await bad_client.prepare_image(Path(one_face_photo).read_bytes(), "detect")
            await bad_client.detect(image)
        except HuemnError as error:
            describe("1. invalid key", error)

    async with HuemnClient(api_key) as client:
        single = await client.prepare_image(Path(one_face_photo).read_bytes(), "compare")
        other = await client.prepare_image(Path(other_photo).read_bytes(), "compare")
        try:
            await client.compare(single, other, "default", idempotency_key=str(uuid.uuid4()))
            print("2. compare succeeded: OTHER_PHOTO has exactly one face, so no 422 this time")
        except HuemnError as error:
            describe("2. compare with a photo that does not have exactly one face", error)

        image = await client.prepare_image(Path(one_face_photo).read_bytes(), "detect")
        result = await with_retry(lambda key: client.detect(image, idempotency_key=key))
        if result is not None:
            print(f"3. detect with retry on 429/503: {len(result['faces'])} face(s), request {result['requestId']}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(USAGE)
    try:
        asyncio.run(main(sys.argv[1], sys.argv[2]))
    except HuemnError as error:
        describe("unexpected error", error)
        sys.exit(1)

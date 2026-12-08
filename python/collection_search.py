import asyncio
import os
import sys
import uuid
from pathlib import Path

from huemn import HuemnClient, HuemnError

SIGN_UP_URL = "https://platform.huemn.com/?entry=signup&utm_source=github&utm_medium=examples&utm_campaign=huemn-examples"
USAGE = (
    "usage: python collection_search.py ENROLL_PHOTO SEARCH_PHOTO\n"
    "ENROLL_PHOTO must show exactly one face of a person who consented to being enrolled.\n"
    "Use photos of yourself or of people who gave you permission."
)
INDEXING_WAIT_SECONDS = int(os.environ.get("HUEMN_INDEXING_WAIT_SECONDS", "30"))
DELETE_POLL_SECONDS = 5
DELETE_POLL_ATTEMPTS = 60


async def wait_for_operation(client, operation_id):
    for _ in range(DELETE_POLL_ATTEMPTS):
        status = await client.get_operation(operation_id)
        state = status["operation"]["state"]
        print(f"  operation state: {state}")
        if state in ("completed", "failed"):
            return state
        await asyncio.sleep(DELETE_POLL_SECONDS)
    return state


async def main(enroll_photo, search_photo):
    api_key = os.environ.get("HUEMN_API_KEY")
    if not api_key:
        sys.exit(f"Set HUEMN_API_KEY. Create a key at {SIGN_UP_URL}")
    subject_ref = "example-subject-0001"
    consent_ref = "example-consent-0001"
    async with HuemnClient(api_key) as client:
        created = await client.create_collection(f"huemn-examples-{uuid.uuid4().hex[:8]}")
        collection_id = created["collection"]["id"]
        print(f"1. created collection {collection_id}")
        try:
            image = await client.prepare_image(
                Path(enroll_photo).read_bytes(),
                "enroll",
                collection_id=collection_id,
                subject_ref=subject_ref,
                consent_ref=consent_ref,
            )
            enrolled = await client.enroll_face(
                collection_id,
                face_id=str(uuid.uuid4()),
                image_base64=image,
                subject_ref=subject_ref,
                consent_ref=consent_ref,
                metadata={"source": "huemn-examples"},
                idempotency_key=str(uuid.uuid4()),
            )
            face_id = enrolled["face"]["id"]
            print(f"2. enrolled face {face_id} (indexing {enrolled['indexingState']})")

            print(f"3. waiting {INDEXING_WAIT_SECONDS} s for indexing (searching earlier is charged and may return nothing)")
            await asyncio.sleep(INDEXING_WAIT_SECONDS)

            probe = await client.prepare_image(Path(search_photo).read_bytes(), "search", collection_id=collection_id)
            found = await client.search_faces(collection_id, probe, "default", limit=5, idempotency_key=str(uuid.uuid4()))
            print(f"4. search request {found['requestId']}: {len(found['matches'])} match(es), threshold {found['threshold']}")
            for match in found["matches"]:
                own = " (the enrolled face)" if match["faceId"] == face_id else ""
                print(f"   face {match['faceId']}{own}: score {match['score']:.4f}, subjectRef {match['subjectRef']}")
            if not found["matches"]:
                print("   No match. Indexing may still be pending; wait longer before searching again.")
            print("   A match means the faces are similar. It is not proof of identity.")
        finally:
            deleted = await client.delete_collection(collection_id)
            print(f"5. deleting collection, operation {deleted['operation']['id']}")
            state = await wait_for_operation(client, deleted["operation"]["id"])
            if state == "completed":
                print("   collection deleted")
            else:
                print("Collection deletion has not completed yet; check the operation again later.", file=sys.stderr)
    if state != "completed":
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(USAGE)
    try:
        asyncio.run(main(sys.argv[1], sys.argv[2]))
    except HuemnError as error:
        sys.exit(f"Huemn error: status={error.status} code={error.code} reason={error.reason} request_id={error.request_id}")

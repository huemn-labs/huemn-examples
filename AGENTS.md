# Huemn integration guide for AI coding agents

Verified against production with `huemn` 0.2.0 (PyPI and npm) on 8 December 2026. Working code: [python/](python/) and [node/](node/). Contract: [openapi.json](openapi.json). Docs: https://docs.huemn.com, https://docs.huemn.com/llms.txt.

## When to use Huemn

Use it when an application needs to find faces in an image (boxes, confidence, optional landmarks/pose/quality), compare two faces (similarity score against a threshold), or search a private collection of consented, enrolled faces with a new photo (for example, finding a participant's photos in an event gallery). It does not return embeddings, does not do liveness detection, and its scores are not proof of identity. Do not use it to identify strangers or to search faces of people who have not consented.

## Install

```sh
pip install huemn==0.2.0   # Python 3.11+, async only (asyncio), import: from huemn import HuemnClient, HuemnError
npm install huemn@0.2.0    # Node 20.3+ or modern browsers, ESM only, import { HuemnClient, HuemnError } from "huemn"
```

```python
async with HuemnClient(os.environ["HUEMN_API_KEY"]) as client:   # key is positional; every method is a coroutine
    image = await client.prepare_image(image_bytes, "detect")
    result = await client.detect(image, idempotency_key=str(uuid.uuid4()))
```

```js
const client = new HuemnClient({ apiKey: process.env.HUEMN_API_KEY });   // options object, not a bare key
const image = await client.prepareImage(bytes, "detect");
const result = await client.detect(image, { idempotencyKey: randomUUID() });
```

Create one client and reuse it. The operating point for compare and search is `"default"`.

## Authentication

- API keys come from https://platform.huemn.com/?entry=signup&utm_source=github&utm_medium=examples&utm_campaign=huemn-examples. Send them as `Authorization: Bearer <key>`.
- Call Huemn **only from a server**. Read the key from an environment variable or a secret manager. Never ship it in browser or mobile code, never log it, never commit it. If a browser must send images, proxy them through your backend.

## Core calls

| Task | Python | TypeScript | REST |
|---|---|---|---|
| Detect | `detect(image, attributes="all")` | `detect(image, { attributes: "all" })` | `POST /v1/faces/detect` |
| Compare 1:1 | `compare(a, b, "default")` | `compare(a, b, "default")` | `POST /v1/faces/compare` |
| Create collection | `create_collection(name)` | `createCollection({ name })` | `POST /v1/collections` |
| Enroll one face | `enroll_face(cid, face_id=uuid, image_base64=img, subject_ref=…, consent_ref=…)` | `enrollFace(cid, { faceId, image, subjectRef, consentRef })` | `POST /v1/collections/{id}/faces` |
| Search | `search_faces(cid, img, "default", limit=5)` | `searchFaces(cid, img, "default", { limit: 5 })` | `POST /v1/collections/{id}/search` |
| Delete collection | `delete_collection(cid)` then `get_operation(op_id)` | `deleteCollection(cid)` then `getOperation(opId)` | `DELETE /v1/collections/{id}`, `GET /v1/operations/{id}` |

Images: `prepare_image(bytes, operation, collection_id=…, subject_ref=…, consent_ref=…)` / `prepareImage(bytes, operation, { collectionId, subjectRef, consentRef })` with operation `detect`, `compare`, `enroll` or `search`. `enroll` and `search` need the collection ID; `enroll` needs the same subject and consent references as the enrollment. Prepare each compare image separately.

Enrollment returns `indexingState: "pending"`. Indexing is asynchronous and there is no free "indexed" signal: wait (the examples wait 30 s) and then search once. Do not poll with searches; each search is billed. Collection and face deletion return an operation; poll `get_operation` / `getOperation` (free) until `completed`.

## Limits

- Formats: JPEG, PNG, WebP. EXIF orientation is applied.
- Size: 1 MiB decoded inline (base64, no `data:` prefix); up to 15 MiB via `prepare_image` / `prepareImage` (private upload ticket). At most 8,192 px per side and 20 megapixels. Resize to ≤1,024 px on the long edge for speed.
- Compare and single-face enrollment need exactly one face per image.
- Search `limit` is 1–100. Metadata: flat string map, up to 50 keys.

## Errors and retries

`HuemnError` fields (0.2.0):

| | Python | TypeScript |
|---|---|---|
| HTTP status (`0` = client-side) | `status` | `status` |
| API error code (`UNAUTHORIZED`, `SINGLE_FACE_REQUIRED`, …) | `code` | `serverCode` (`code` is the stable client code, e.g. `REQUEST_FAILED`, `INSUFFICIENT_CREDITS`, `SERVICE_OVERLOADED`) |
| Sub-reason (`NO_FACE_DETECTED`, `MULTIPLE_FACES_DETECTED`) | `reason` | `reason` |
| Request ID for support | `request_id` | `requestId` |
| Retry hints | `retryable`, `retry_after` | `retryable`, `retryAfterSeconds` |

- 401 `UNAUTHORIZED`: bad or revoked key. Do not retry.
- 402 `INSUFFICIENT_CREDITS`: buy credits. Do not retry automatically.
- 422 `SINGLE_FACE_REQUIRED`: ask for a photo with exactly one face. Free.
- 429 or 503 (`retryable` is true): back off, honour the retry-after value, and retry **with the same idempotency key** and the same input. Without a key, a retry can be admitted and billed again.
- 409 `ADMISSION_ALREADY_EXISTS` (Python: `HuemnAdmissionReplay`, catch it before `HuemnError`): an earlier attempt with that key was admitted; it does not replay the result.
- Idempotency keys: 16–128 chars of `[A-Za-z0-9._:-]`; a UUID works. The SDKs never retry by themselves.

## Pricing

$1 per 1,000 billed images, with automatic monthly volume discounts (https://www.huemn.com/pricing/, `GET /v1/pricing`). Only successful requests are billed; failed requests, reads and deletions are free. Verify your email before creating an organization. Eligible users can receive a $1 trial once while funds remain. Check **Billing** for your available credit.

## Privacy rules

- Process only images the user is authorized to process. Enroll only people who consented; pass an opaque `consentRef` that points to your consent record.
- Use opaque IDs for `subjectRef`, `consentRef` and metadata. No names, emails or sensitive data.
- Present results as similarity, never as identity proof. Keep a human in the loop for consequential decisions.
- Delete faces and collections when no longer needed, and confirm the deletion operation completed. `withdraw_consent` / `withdrawConsent` and `request_erasure` / `requestErasure` handle consent withdrawal and subject erasure.
- One collection per end customer or tenant; isolation is enforced by collection.
- Never commit face images, API keys or customer data. Test with photos of yourself or of people who agreed.

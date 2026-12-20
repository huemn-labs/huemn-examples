# Huemn examples

Runnable Python and Node.js examples for the [Huemn](https://docs.huemn.com) face API: detect faces in a photo, compare two faces, and search a collection of enrolled faces.

Huemn is a REST API at `https://api.huemn.com` with official SDKs for Python and TypeScript/JavaScript, both published as `huemn`. It offers:

- **Face detection**: bounding boxes and confidence for every face, with optional landmarks, pose, orientation and quality.
- **Face comparison**: a similarity score for two faces, with the threshold for the operating point you choose and a `match` flag.
- **Collections**: isolated face collections. Enroll faces of people who consented, search them with a new photo, and delete faces or whole collections.

The API returns no embeddings or biometric templates. Similarity is not proof of identity.

| Example | Python | Node.js | What it does |
|---|---|---|---|
| Detect | [python/detect.py](python/detect.py) | [node/detect.mjs](node/detect.mjs) | Finds faces in one photo and prints boxes, confidence and quality. |
| Compare | [python/compare.py](python/compare.py) | [node/compare.mjs](node/compare.mjs) | Compares the faces in two photos and prints the score and threshold. |
| Collection search | [python/collection_search.py](python/collection_search.py) | [node/collection-search.mjs](node/collection-search.mjs) | Creates a collection, enrolls one consented face, waits for indexing, searches once, then deletes the collection and waits until the deletion completes. |
| Errors | [python/errors.py](python/errors.py) | [node/errors.mjs](node/errors.mjs) | Shows how to handle 401, 422 and retryable 429/503 errors, retrying with the same idempotency key. |

The repository contains no face images. Every script takes image paths as arguments: use photos of yourself, or of people who gave you permission.

## Get an API key

1. Sign up at [platform.huemn.com](https://platform.huemn.com/?entry=signup&utm_source=github&utm_medium=examples&utm_campaign=huemn-examples). Verify your email before creating an organization. Eligible users can receive a $1 trial once while funds remain. Check **Billing** for your available credit.
2. Create a key with **Detect faces** permission for this example. Set it in your local environment:

   ```sh
   export HUEMN_API_KEY="paste-your-key-here"
   ```

Keep the key on your server or machine. Never put it in browser code, mobile apps or a repository.

## Make your first API call (5 minutes)

You need one JPEG, PNG or WebP photo with a face (yours, or one you have permission to use), at most 15 MiB.

**Python** (3.11 or later):

```sh
git clone https://github.com/huemn-labs/huemn-examples.git
cd huemn-examples/python
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt        # installs huemn 0.2.0
python detect.py ~/Pictures/me.jpg
```

**Node.js** (20.3 or later):

```sh
cd huemn-examples/node
npm install                            # installs huemn 0.2.0
node detect.mjs ~/Pictures/me.jpg
```

Output looks like this:

```text
request 0f5c…: 1 face(s)
  face 1: confidence 0.835, quality high, box left=0.344 top=0.146 width=0.175 height=0.193
```

Box values are fractions of the image width and height. A successful response with an empty `faces` array means no faces were found.

**curl** (images up to 1 MiB):

```sh
(
  case ${HUEMN_API_KEY:-} in
    *[![:space:]]*) ;;
    *) echo "Set HUEMN_API_KEY first." >&2; exit 1 ;;
  esac
  if [ ! -f me.jpg ] || [ ! -r me.jpg ] || [ ! -s me.jpg ] || [ "$(wc -c < me.jpg)" -gt 1048576 ]; then
    echo "Use a readable, non-empty me.jpg of at most 1 MiB." >&2
    exit 1
  fi
  encoded=$(base64 < me.jpg) || exit 1
  printf '{"image":{"base64":"%s"}}' "$(printf '%s' "$encoded" | tr -d '\n\r')" |
    curl -sS --fail-with-body https://api.huemn.com/v1/faces/detect \
      -H "Authorization: Bearer $HUEMN_API_KEY" \
      -H "Content-Type: application/json" \
      --data-binary @-
)
```

To use the SDKs in your own project:

```sh
pip install huemn==0.2.0
npm install huemn@0.2.0
```

```python
import asyncio, os
from pathlib import Path
from huemn import HuemnClient

async def main():
    async with HuemnClient(os.environ["HUEMN_API_KEY"]) as client:
        image = await client.prepare_image(Path("me.jpg").read_bytes(), "detect")
        print(await client.detect(image))

asyncio.run(main())
```

```js
import { readFile } from "node:fs/promises";
import { HuemnClient } from "huemn";

const client = new HuemnClient({ apiKey: process.env.HUEMN_API_KEY });
const image = await client.prepareImage(await readFile("me.jpg"), "detect");
console.log(await client.detect(image));
```

`prepare_image` / `prepareImage` sends images up to 1 MiB inline and uploads larger ones (up to 15 MiB) through a private upload ticket, so the same code handles both.

## Pricing

**$1 per 1,000 billed images**, with automatic monthly volume discounts. Only successfully processed requests are billed. Failed requests, reads and deletions are free. See [huemn.com/pricing](https://www.huemn.com/pricing/) or the live price list at `GET https://api.huemn.com/v1/pricing`.

Running all eight examples once makes 10 successful billed requests (about $0.01).

## Limits and errors

- Images: JPEG, PNG or WebP. Up to 1 MiB inline as base64; up to 15 MiB through `prepare_image` / `prepareImage`. Up to 8,192 pixels per side and 20 megapixels. For speed, resize to at most 1,024 px on the long edge.
- Compare and single-face enrollment need exactly one face per image. Otherwise the API returns 422 `SINGLE_FACE_REQUIRED` with reason `NO_FACE_DETECTED` or `MULTIPLE_FACES_DETECTED`.
- 401 means the key is missing or invalid. 402 `INSUFFICIENT_CREDITS` means the organization needs credits.
- 429 and 503 are temporary. Back off (honour `Retry-After` when present) and retry charged calls with the **same idempotency key** so a retry is never billed twice. The SDKs never retry on their own.
- Enrollment is indexed asynchronously. Searching before indexing completes is billed and may return no match, so wait instead of polling with searches.

See [errors.py](python/errors.py) / [errors.mjs](node/errors.mjs) and the [integration guide](https://docs.huemn.com/integration-guide).

## What else is here

- [openapi.json](openapi.json): the public OpenAPI 3.1 contract that [docs.huemn.com/api-reference](https://docs.huemn.com/api-reference) renders (only `/health` and `/v1/*` routes).
- [postman/](postman/): a Postman collection covering every public operation, with redacted example responses.
- [AGENTS.md](AGENTS.md): a compact integration guide for AI coding agents.
- [scripts/run-all](scripts/run-all): runs every example against production with your key.
- CI checks syntax, lint and types offline; it never calls the API.

```sh
scripts/run-all FACE_PHOTO SAME_PERSON_PHOTO OTHER_PHOTO
```

`OTHER_PHOTO` should show no face or several faces, so the errors example can show a 422.

## Responsible use

- Send only images you are authorized to process. Enroll a face only with the person's consent, and record that consent (the examples pass an opaque `consentRef`).
- A similarity score or a search match means two faces look alike. It is not proof of identity and not a liveness check. Keep a human in the loop for decisions that affect people.
- Use opaque references for `subjectRef`, `consentRef` and metadata. Do not put names, emails or other sensitive personal data there.
- Delete faces and collections you no longer need. Deletion is asynchronous: poll the returned operation until it is `completed`.

## Links

- Documentation: https://docs.huemn.com
- API reference: https://docs.huemn.com/api-reference
- Machine-readable docs: https://docs.huemn.com/llms.txt
- Python SDK: https://pypi.org/project/huemn/
- TypeScript SDK: https://www.npmjs.com/package/huemn

## License

[Apache-2.0](LICENSE), like the SDKs.

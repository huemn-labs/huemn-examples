# Node.js examples

Node.js 20.3 or later, [`huemn`](https://www.npmjs.com/package/huemn) 0.2.0 (ESM). The files are plain JavaScript modules with JSDoc types, so they run without a build step and are type-checked against the SDK's declarations in CI.

```sh
npm install
export HUEMN_API_KEY="paste-your-key-here"
```

Use photos of yourself or of people who gave you permission. JPEG, PNG or WebP, up to 15 MiB.

| Command | Billed requests |
|---|---|
| `node detect.mjs PHOTO` | 1 |
| `node compare.mjs PHOTO_A PHOTO_B` (one face in each) | 1 |
| `node collection-search.mjs ENROLL_PHOTO SEARCH_PHOTO` | 2 (enroll, search) |
| `node errors.mjs ONE_FACE_PHOTO OTHER_PHOTO` (`OTHER_PHOTO`: no face or several) | 1 (the 401 and 422 calls are free) |

`collection-search.mjs` waits 30 seconds for indexing before its single search. Set `HUEMN_INDEXING_WAIT_SECONDS` to change that. It always deletes the collection it created and waits until the deletion operation completes.

`npm run check` type-checks the examples with TypeScript (`jsconfig.json`).

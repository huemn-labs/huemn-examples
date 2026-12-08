# Postman collection

[huemn.postman_collection.json](huemn.postman_collection.json) is a Postman Collection v2.1 covering every public operation in [../openapi.json](../openapi.json), in tutorial order: Getting started, Face detection, Face comparison, Collections, Enrollment, Search, Privacy and deletion, Cleanup, and Errors and limits.

1. In Postman choose **Import** and select the file.
2. Paste your API key into the `apiKey` collection variable's **Current value** only. The file ships it empty; never commit or share a filled-in copy.
3. Set `imageBase64` (and `targetImageBase64` / `groupImageBase64` for compare and error requests) to base64 of photos of yourself or of people who gave permission, without a `data:` prefix and at most 1 MiB decoded. For an upload ticket, also set `imageContentLength` and `imageSha256`.

`collectionId` and `operationId` are filled in by the create, delete and erasure requests. Running the whole collection top to bottom deletes the demo collection last.

Saved examples are real production responses from 8 December 2026 with request, face, collection, batch, upload and operation IDs replaced by placeholders, and upload-ticket signatures, checksums and account identifiers redacted. They contain no images.

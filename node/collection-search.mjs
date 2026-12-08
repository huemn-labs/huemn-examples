import { randomUUID } from "node:crypto";
import { readFile } from "node:fs/promises";
import { setTimeout as sleep } from "node:timers/promises";
import { HuemnClient, HuemnError } from "huemn";

const SIGN_UP_URL = "https://platform.huemn.com/?entry=signup&utm_source=github&utm_medium=examples&utm_campaign=huemn-examples";
const args = process.argv.slice(2);
if (args.length !== 2) {
  console.error(
    "usage: node collection-search.mjs ENROLL_PHOTO SEARCH_PHOTO\n" +
      "ENROLL_PHOTO must show exactly one face of a person who consented to being enrolled.\n" +
      "Use photos of yourself or of people who gave you permission.",
  );
  process.exit(1);
}
const apiKey = process.env.HUEMN_API_KEY;
if (!apiKey) {
  console.error(`Set HUEMN_API_KEY. Create a key at ${SIGN_UP_URL}`);
  process.exit(1);
}

const INDEXING_WAIT_SECONDS = Number(process.env.HUEMN_INDEXING_WAIT_SECONDS ?? "30");
const DELETE_POLL_MS = 5_000;
const DELETE_POLL_ATTEMPTS = 60;
const subjectRef = "example-subject-0001";
const consentRef = "example-consent-0001";
const client = new HuemnClient({ apiKey });

/** @param {string} operationId */
async function waitForOperation(operationId) {
  let state = "pending";
  for (let attempt = 0; attempt < DELETE_POLL_ATTEMPTS; attempt += 1) {
    state = (await client.getOperation(operationId)).operation.state;
    console.log(`  operation state: ${state}`);
    if (state === "completed" || state === "failed") return state;
    await sleep(DELETE_POLL_MS);
  }
  return state;
}

async function run() {
  const created = await client.createCollection({ name: `huemn-examples-${randomUUID().slice(0, 8)}` });
  const collectionId = created.collection.id;
  console.log(`1. created collection ${collectionId}`);
  try {
    const image = await client.prepareImage(await readFile(args[0]), "enroll", { collectionId, subjectRef, consentRef });
    const enrolled = await client.enrollFace(
      collectionId,
      { faceId: randomUUID(), image, subjectRef, consentRef, metadata: { source: "huemn-examples" } },
      { idempotencyKey: randomUUID() },
    );
    const faceId = enrolled.face.id;
    console.log(`2. enrolled face ${faceId} (indexing ${enrolled.indexingState})`);

    console.log(`3. waiting ${INDEXING_WAIT_SECONDS} s for indexing (searching earlier is charged and may return nothing)`);
    await sleep(INDEXING_WAIT_SECONDS * 1000);

    const probe = await client.prepareImage(await readFile(args[1]), "search", { collectionId });
    const found = await client.searchFaces(collectionId, probe, "default", { limit: 5, idempotencyKey: randomUUID() });
    console.log(`4. search request ${found.requestId}: ${found.matches.length} match(es), threshold ${found.threshold}`);
    for (const match of found.matches) {
      const own = match.faceId === faceId ? " (the enrolled face)" : "";
      console.log(`   face ${match.faceId}${own}: score ${match.score.toFixed(4)}, subjectRef ${match.subjectRef}`);
    }
    if (found.matches.length === 0) console.log("   No match. Indexing may still be pending; wait longer before searching again.");
    console.log("   A match means the faces are similar. It is not proof of identity.");
  } finally {
    const deleted = await client.deleteCollection(collectionId);
    console.log(`5. deleting collection, operation ${deleted.operation.id}`);
    const state = await waitForOperation(deleted.operation.id);
    if (state !== "completed") {
      console.error("Collection deletion has not completed yet; check the operation again later.");
      process.exitCode = 1;
    } else {
      console.log("   collection deleted");
    }
  }
}

try {
  await run();
} catch (error) {
  if (!(error instanceof HuemnError)) throw error;
  console.error(`Huemn error: status=${error.status} code=${error.code} serverCode=${error.serverCode} reason=${error.reason} requestId=${error.requestId}`);
  process.exitCode = 1;
}

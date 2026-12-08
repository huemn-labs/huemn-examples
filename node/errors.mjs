import { randomUUID } from "node:crypto";
import { readFile } from "node:fs/promises";
import { setTimeout as sleep } from "node:timers/promises";
import { HuemnClient, HuemnError } from "huemn";

const SIGN_UP_URL = "https://platform.huemn.com/?entry=signup&utm_source=github&utm_medium=examples&utm_campaign=huemn-examples";
const args = process.argv.slice(2);
if (args.length !== 2) {
  console.error(
    "usage: node errors.mjs ONE_FACE_PHOTO OTHER_PHOTO\n" +
      "OTHER_PHOTO should show no face (for example a landscape) or several faces, to trigger a 422.\n" +
      "Use photos of yourself or of people who gave you permission.",
  );
  process.exit(1);
}
const apiKey = process.env.HUEMN_API_KEY;
if (!apiKey) {
  console.error(`Set HUEMN_API_KEY. Create a key at ${SIGN_UP_URL}`);
  process.exit(1);
}

const WELL_FORMED_INVALID_KEY = "hmn_live_" + "0".repeat(43);
const MAX_ATTEMPTS = 4;

/** @param {HuemnError} error */
function explain(error) {
  if (error.status === 401) return "The API key is missing, revoked or wrong. Create a new key in the platform.";
  if (error.status === 402 && error.code === "INSUFFICIENT_CREDITS") return "The organization is out of credits. Buy credits in the platform, then retry.";
  if (error.status === 403) return "The key lacks the scope for this operation.";
  if (error.status === 422 && error.serverCode === "SINGLE_FACE_REQUIRED") return `Each image must contain exactly one face (reason: ${error.reason}).`;
  if (error.retryable) return "Temporary overload. Back off and retry with the same idempotency key.";
  return "Keep the request ID for support.";
}

/** @param {string} label @param {HuemnError} error */
function describe(label, error) {
  console.log(`${label}: status=${error.status} code=${error.code} serverCode=${error.serverCode} reason=${error.reason} requestId=${error.requestId}`);
  console.log(`  -> ${explain(error)}`);
}

/**
 * @template T
 * @param {(idempotencyKey: string) => Promise<T>} call
 * @returns {Promise<T | null>}
 */
async function withRetry(call) {
  const idempotencyKey = randomUUID();
  for (let attempt = 1; ; attempt += 1) {
    try {
      return await call(idempotencyKey);
    } catch (error) {
      if (!(error instanceof HuemnError)) throw error;
      if (error.code === "ADMISSION_ALREADY_EXISTS") {
        console.log(`  an earlier attempt with this key was already admitted (state ${error.admission?.state})`);
        return null;
      }
      if (!error.retryable || attempt === MAX_ATTEMPTS) throw error;
      const delay = error.retryAfterSeconds ?? 2 ** attempt;
      console.log(`  attempt ${attempt} got ${error.status} ${error.code}; retrying in ${delay} s with the same key`);
      await sleep(delay * 1000);
    }
  }
}

try {
  const badClient = new HuemnClient({ apiKey: WELL_FORMED_INVALID_KEY });
  try {
    await badClient.detect(await badClient.prepareImage(await readFile(args[0]), "detect"));
  } catch (error) {
    if (!(error instanceof HuemnError)) throw error;
    describe("1. invalid key", error);
  }

  const client = new HuemnClient({ apiKey });
  const single = await client.prepareImage(await readFile(args[0]), "compare");
  const other = await client.prepareImage(await readFile(args[1]), "compare");
  try {
    await client.compare(single, other, "default", { idempotencyKey: randomUUID() });
    console.log("2. compare succeeded: OTHER_PHOTO has exactly one face, so no 422 this time");
  } catch (error) {
    if (!(error instanceof HuemnError)) throw error;
    describe("2. compare with a photo that does not have exactly one face", error);
  }

  const image = await client.prepareImage(await readFile(args[0]), "detect");
  const result = await withRetry((idempotencyKey) => client.detect(image, { idempotencyKey }));
  if (result) console.log(`3. detect with retry on 429/503: ${result.faces.length} face(s), request ${result.requestId}`);
} catch (error) {
  if (!(error instanceof HuemnError)) throw error;
  describe("unexpected error", error);
  process.exitCode = 1;
}

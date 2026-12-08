import { randomUUID } from "node:crypto";
import { readFile } from "node:fs/promises";
import { HuemnClient, HuemnError } from "huemn";

const SIGN_UP_URL = "https://platform.huemn.com/?entry=signup&utm_source=github&utm_medium=examples&utm_campaign=huemn-examples";
const args = process.argv.slice(2);
if (args.length !== 2) {
  console.error(
    "usage: node compare.mjs PHOTO_A PHOTO_B\n" +
      "Each photo must show exactly one face. Use photos of yourself or of people who gave you permission.",
  );
  process.exit(1);
}
const apiKey = process.env.HUEMN_API_KEY;
if (!apiKey) {
  console.error(`Set HUEMN_API_KEY. Create a key at ${SIGN_UP_URL}`);
  process.exit(1);
}

const client = new HuemnClient({ apiKey });
try {
  const source = await client.prepareImage(await readFile(args[0]), "compare");
  const target = await client.prepareImage(await readFile(args[1]), "compare");
  const result = await client.compare(source, target, "default", { idempotencyKey: randomUUID() });
  const verdict = result.match ? "above" : "below";
  console.log(`request ${result.requestId}: score ${result.score.toFixed(4)} is ${verdict} the threshold ${result.threshold}`);
  console.log("A score above the threshold means the faces are similar. It is not proof of identity.");
} catch (error) {
  if (!(error instanceof HuemnError)) throw error;
  console.error(`Huemn error: status=${error.status} code=${error.code} serverCode=${error.serverCode} reason=${error.reason} requestId=${error.requestId}`);
  process.exitCode = 1;
}

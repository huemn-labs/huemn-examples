import { randomUUID } from "node:crypto";
import { readFile } from "node:fs/promises";
import { HuemnClient, HuemnError } from "huemn";

const SIGN_UP_URL = "https://platform.huemn.com/?entry=signup&utm_source=github&utm_medium=examples&utm_campaign=huemn-examples";
const args = process.argv.slice(2);
if (args.length !== 1) {
  console.error("usage: node detect.mjs PHOTO\nUse a photo of yourself or of someone who gave you permission.");
  process.exit(1);
}
const apiKey = process.env.HUEMN_API_KEY;
if (!apiKey) {
  console.error(`Set HUEMN_API_KEY. Create a key at ${SIGN_UP_URL}`);
  process.exit(1);
}

const client = new HuemnClient({ apiKey });
try {
  const image = await client.prepareImage(await readFile(args[0]), "detect");
  const result = await client.detect(image, { attributes: "all", idempotencyKey: randomUUID() });
  console.log(`request ${result.requestId}: ${result.faces.length} face(s)`);
  result.faces.forEach((face, index) => {
    const box = face.boundingBox;
    console.log(
      `  face ${index + 1}: confidence ${face.confidence.toFixed(3)}, quality ${face.quality?.class ?? "n/a"}, ` +
        `box left=${box.left.toFixed(3)} top=${box.top.toFixed(3)} width=${box.width.toFixed(3)} height=${box.height.toFixed(3)}`,
    );
  });
} catch (error) {
  if (!(error instanceof HuemnError)) throw error;
  console.error(`Huemn error: status=${error.status} code=${error.code} serverCode=${error.serverCode} reason=${error.reason} requestId=${error.requestId}`);
  process.exitCode = 1;
}

// The three Blob calls of scripts/backup_database.py (#889). Copied next to its own
// node_modules by the workflow, so the app's dependencies stay as they are.
import { createReadStream } from 'node:fs';
import { del, list, put } from '@vercel/blob';

const token = process.env.BACKUP_BLOB_TOKEN;
const [command, ...args] = process.argv.slice(2);

if (command === 'put') {
  const [file, pathname] = args;
  await put(pathname, createReadStream(file), { access: 'private', token, addRandomSuffix: false, multipart: true });
} else if (command === 'list') {
  const blobs = [];
  let cursor;
  do {
    const page = await list({ prefix: args[0], token, cursor });
    blobs.push(...page.blobs.map(({ url, uploadedAt }) => ({ url, uploadedAt })));
    cursor = page.cursor;
  } while (cursor);
  console.log(JSON.stringify(blobs));
} else if (command === 'del') {
  await del(args, { token });
} else {
  console.error(`unknown command: ${command}`);
  process.exit(1);
}

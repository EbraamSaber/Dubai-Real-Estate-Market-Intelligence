// On Windows, Next writes prefetch payloads as "__next.page/__PAGE__.txt" but the browser asks for
// "__next.page.__PAGE__.txt". Copy each nested file to the dotted name it is requested by.
import { copyFile, readdir } from "node:fs/promises";
import { join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

const out = fileURLToPath(new URL("./out/", import.meta.url));
for (const entry of await readdir(out, { recursive: true, withFileTypes: true })) {
  if (!entry.isFile()) continue;
  const parts = relative(out, join(entry.parentPath, entry.name)).split(sep);
  const start = parts.findIndex((p) => p.startsWith("__next."));
  if (start >= 0 && start < parts.length - 1) {
    await copyFile(join(out, ...parts), join(out, ...parts.slice(0, start), parts.slice(start).join(".")));
  }
}

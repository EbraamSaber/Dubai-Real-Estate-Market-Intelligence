import { fileURLToPath } from "node:url";

/** Static export: plain files that read precomputed JSON from /data. Shared code lives one level up. */
const nextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  turbopack: { root: fileURLToPath(new URL("..", import.meta.url)) },
};

export default nextConfig;

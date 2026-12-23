/** Static export: the site is plain files and reads precomputed JSON from /data. */
const nextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
};

export default nextConfig;

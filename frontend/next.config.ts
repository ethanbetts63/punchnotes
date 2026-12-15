import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import type { NextConfig } from "next";

/**
 * The articles' markdown, read while building and inlined into the server bundle as ARTICLE_SOURCES (lib/articles):
 * the Cloudflare Worker has no `articles/` directory to read at request time. Under `next dev` an edited article
 * shows after a restart.
 */
const ARTICLES_DIR = path.join(process.cwd(), "articles");
const ARTICLE_SOURCES = JSON.stringify(
  Object.fromEntries(
    readdirSync(ARTICLES_DIR)
      .filter((file) => file.endsWith(".md"))
      .map((file) => [file, readFileSync(path.join(ARTICLES_DIR, file), "utf8")]),
  ),
);

const nextConfig: NextConfig = {
  env: { ARTICLE_SOURCES },

  // Prevent Next.js from redirecting trailing-slash URLs to their non-slash
  // equivalents — without this, Django's APPEND_SLASH causes redirect loops.
  skipTrailingSlashRedirect: true,

  images: {
    remotePatterns: [
      {
        protocol: "https",
        hostname: "api.punchnotes.app",
        pathname: "/media/**",
      },
      {
        protocol: "http",
        hostname: "localhost",
        port: "8000",
        pathname: "/media/**",
      },
      {
        protocol: "https",
        hostname: "img.youtube.com",
        pathname: "/vi/**",
      },
    ],
    minimumCacheTTL: 60 * 60 * 24 * 31,
  },

  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          // Vercel adds this to every response itself; Cloudflare does not.
          { key: "Strict-Transport-Security", value: "max-age=63072000" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
    ];
  },

  async redirects() {
    return [
      {
        source: "/",
        destination: "/killtony",
        permanent: true,
      },
      {
        source: "/killtony/plagiarism",
        destination: "/joke-originality-checker",
        permanent: true,
      },
    ];
  },

  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${process.env.DJANGO_API_URL ?? "http://localhost:8000"}/api/:path*/`,
      },
    ];
  },
};

export default nextConfig;

import { marked } from 'marked';
import { getArticlePageMeta } from '@/lib/articleMeta';

const AUTHOR_NAME = 'Ethan Betts';

/**
 * Every article's markdown, keyed by file name, read from `articles/` by next.config.ts while building and inlined
 * into the server bundle. Not read from disk per request: the Cloudflare Worker has no `articles/` directory, only
 * what the build bundled. (Not `import.meta.glob`: that is Turbopack's alone, and `npm run dev` runs webpack.)
 */
const SOURCES: Record<string, string> = JSON.parse(process.env.ARTICLE_SOURCES ?? '{}');

/** Before the move to Cloudflare these came from file timestamps, which in a build are the checkout's time. */
const FALLBACK_DATE = '2026-07-01';

export interface ArticleMeta {
  slug: string;
  title: string;
  excerpt: string;
  authorName: string;
  publishedDate: string;
  lastModified: string;
}

export interface Article extends ArticleMeta {
  html: string;
}

function slugFromFilename(filename: string): string {
  return filename.replace(/\.md$/, '');
}

function extractTitle(markdown: string): string {
  const match = markdown.match(/^#\s+(.+)$/m);
  return match ? match[1].trim() : 'Untitled';
}

function extractExcerpt(markdown: string): string {
  const lines = markdown.split('\n');
  for (const line of lines) {
    const trimmed = line.trim();
    if (trimmed && !trimmed.startsWith('#') && !trimmed.startsWith('---') && !trimmed.startsWith('|')) {
      return trimmed.slice(0, 160).replace(/\*\*/g, '').replace(/\[([^\]]+)\]\([^)]+\)/g, '$1');
    }
  }
  return '';
}

function articleFilenames(): string[] {
  return Object.keys(SOURCES).sort();
}

export function getAllArticleMeta(): ArticleMeta[] {
  return articleFilenames().map((filename) => {
    const slug = slugFromFilename(filename);
    const raw = SOURCES[filename];

    const pageMeta = getArticlePageMeta(slug);
    return {
      slug,
      title: pageMeta?.title ?? extractTitle(raw),
      excerpt: pageMeta?.description ?? extractExcerpt(raw),
      authorName: AUTHOR_NAME,
      publishedDate: pageMeta?.publishedDate ?? FALLBACK_DATE,
      lastModified: pageMeta?.modifiedDate ?? pageMeta?.publishedDate ?? FALLBACK_DATE,
    };
  });
}

export function getAllArticleSlugs(): string[] {
  return articleFilenames().map(slugFromFilename);
}

export async function getArticleBySlug(slug: string): Promise<Article | null> {
  const raw = SOURCES[`${slug}.md`];
  if (raw === undefined) return null;

  const html = await marked(raw, { gfm: true });
  const pageMeta = getArticlePageMeta(slug);

  return {
    slug,
    title: pageMeta?.title ?? extractTitle(raw),
    excerpt: pageMeta?.description ?? extractExcerpt(raw),
    authorName: AUTHOR_NAME,
    publishedDate: pageMeta?.publishedDate ?? FALLBACK_DATE,
    lastModified: pageMeta?.modifiedDate ?? pageMeta?.publishedDate ?? FALLBACK_DATE,
    html,
  };
}

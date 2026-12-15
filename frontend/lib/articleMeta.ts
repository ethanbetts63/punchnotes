interface ArticlePageMeta {
  title: string;
  description: string;
  publishedDate: string;
  /** The article's last real edit (its git history), for Article schema's dateModified. */
  modifiedDate?: string;
}

const metaBySlug: Record<string, ArticlePageMeta> = {
  'how-to-annotate-jokes': {
    title: 'How to Annotate Jokes',
    description:
      "Every joke in the Kill Tony database is annotated at the line level and assigned one of nine structural types. Here's exactly how that works.",
    publishedDate: '2026-07-01',
    modifiedDate: '2026-07-13',
  },
};

export function getArticlePageMeta(slug: string): ArticlePageMeta | null {
  return metaBySlug[slug] ?? null;
}

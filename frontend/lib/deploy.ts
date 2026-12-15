/**
 * Whether the Cloudflare Worker is serving this deployment, from the Worker's own `DEPLOY_HOST=cloudflare`
 * (`wrangler.jsonc`, and the environment of the build `npm run deploy` runs), never from a request header. Vercel
 * leaves it unset. See _docs/deployment.md.
 */
export function onCloudflare(): boolean {
  return process.env.DEPLOY_HOST === "cloudflare";
}

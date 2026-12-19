# Search engines: what is in place and what the owner does

## In the repository (built on every deploy)
- `index.html`: canonical, `hreflang` (he `/`, ru `/ru/`, en `/en/`), schema.org WebApplication, a `<noscript>` text with city links.
- `tools/seo.py`: writes `/ru/`, `/en/`, `/c/<city>/`, `/ru/c/<city>/`, `/en/c/<city>/` and `sitemap.xml` from `data/shops.json`
  (stdlib only; the deploy workflow runs it, the output is not committed). Add a city: one line in `CITIES`.
- `robots.txt` points to `https://betahopen.app/sitemap.xml`.

The pages state counts of places by kind and never claim that something is open now. Opening hours that staff loaded live in the
database, not in `shops.json`, so the pages do not report how many places have hours.

## What the owner does (needs the owner's Google / Microsoft accounts)
1. Google Search Console → add property `https://betahopen.app/` → verify. Done with the HTML file `googleca3a458bfdbb1d53.html` in the
   repository root (do not delete it: Google re-checks it). Other ways, if ever needed: «HTML tag» gives a
   `<meta name="google-site-verification" content="…">` line; send it and it goes into `index.html` (a release, as every change).
   Alternative with no release: DNS TXT record on the domain.
2. Search Console → Sitemaps → submit `sitemap.xml`. Then «URL inspection» → «Request indexing» for `/`, `/ru/`, `/en/`.
3. Bing Webmaster Tools → «Import from Google Search Console» (one click) feeds Bing and also DuckDuckGo/Yahoo.
4. Free links that help ranking: Google Business Profile for the project, Facebook groups of Israeli cities and of Russian-speaking
   Israelis, directories of Israeli apps. The more sites link to `betahopen.app`, the faster the city pages rank.

First results usually appear in 1–4 weeks; Search Console «Performance» shows queries and clicks.

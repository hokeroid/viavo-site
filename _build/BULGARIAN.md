# Bulgarian website

`bg` is a full app language since the App Store release 1.1.9 (December 2026): the app's screens, speech recognition and spoken replies are Bulgarian, and the App Store lists Bulgarian among the app's 32 languages. The Bulgarian home is built like every other home, and the site counts 32 languages.

- Homepage: `content/bg.json` and `content/safety/bg.json`; search answer and its FAQ schema: `seo/pages/bg/glasov-asistent-carplay.md`; support: `legal-src/support/bg/index.html`.
- The legal texts remain the existing English/Russian originals. Bulgarian support links to both; the home page labels English legal and press links. Do not list those original pages as Bulgarian alternates.
- The site uses the checked-in SEO inputs in `seo/root/` and `seo/jsonld/`. The Bulgarian home belongs to the home hreflang group, support to the support group, and the Bulgarian-only guide has no equivalent in another language.
- From the repository root, run `python3 -IB _build/og.py bg` when the hero changes, then `python3 -IB _build/build.py`. Commit the generated pages, sitemap and assets with their sources. Use `-B` to avoid updating Python caches.

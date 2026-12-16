# CA Atik Bhayani & Associates website

Static site built by `build.py` and hosted on GitHub Pages.

## Publish a weekly article
1. Copy `content/articles/_TEMPLATE.md` to `content/articles/YYYY-MM-DD-short-title.md`.
2. Set `title`, `date`, `summary`, `tag`. Write the article below the second `---` line.
3. Commit and push. The article appears on its `date` (IST).
   The site rebuilds every Monday 9:00 AM IST and on every push, so you can prepare several weeks ahead.
4. Add `draft: true` to keep an article hidden until reviewed.

## Preview locally
`python3 build.py` then open `dist/index.html`.

## Custom domain
Add a file named `CNAME` containing the domain, set the DNS records, then enable HTTPS in Settings > Pages.

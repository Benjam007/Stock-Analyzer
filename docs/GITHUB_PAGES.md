# GitHub Pages readiness

Hosting route: GitHub Pages, not Netlify.

The dashboard uses a relative Vite base (`./`) and loads data through `import.meta.env.BASE_URL`, so project-site subpaths such as `/Stock-Analyzer/` work.

Manual steps for Benjamin:
1. In GitHub repo Settings -> Pages, confirm the source matches the deployment workflow (gh-pages branch from the existing action, or GitHub Actions if changed).
2. Confirm data-licence limits before publishing vendor prices publicly; personal-research API tiers may not allow public display.
3. Run the workflow manually once, open the Pages URL, and verify summary/detail JSON loads under the subpath.
4. Check the dashboard shows Watch / Research deeper / Entry zone / Avoid / Insufficient data, never legacy Strong Buy labels.

Legacy recommendation strings in old JSON are normalised in the dashboard, but the pipeline should emit new labels at source.

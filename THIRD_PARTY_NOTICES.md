# Third-party notices

## unslop (design review list)
- Author: Damir Sokolovsky (https://x.com/heydamir), https://heydamir.design/unslop
- License: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)
- Version used: commit 620163e
- Use: the signs list in `skills/unslop/references/signs.md` was used to review the site's screenshots (website/UNSLOP_REVIEW.md). No unslop text or code is shipped in the site.

## Site build tools
- Vite and TypeScript (MIT) are build-time dependencies in website/package.json; they are not bundled as source into the page.

## Python dependencies
- numpy 2.3.5 (BSD 3-Clause), pyarrow 22.0.0 (Apache 2.0), pytest 8.4.2 (MIT), pinned in environment/uv.lock. Installed at run time; not vendored.

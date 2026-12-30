# LibreCrawl, patched to be gentle

[LibreCrawl](https://github.com/PhialsBasement/LibreCrawl) (MIT) ignores its own delay for images, redirects and HEAD requests.
This keeps only a small patch, not a copy.

- At least 1.2 seconds between two requests to one host, redirects included (`LIBRECRAWL_MIN_GAP`).
- No HEAD request to the site being checked, and no browser mode.
- `POST /api/crawls/<id>/stop` stops a check from any session.

**Updating:** deploy again. The build takes the newest LibreCrawl, applies `gentle.patch` and runs `gentle_tests.py`.
If either fails, the build stops and the running version stays up. Then refresh the patch.

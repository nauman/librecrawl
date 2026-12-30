"""Our own guard: with LIBRECRAWL_MIN_GAP set, a site is never sent two
requests closer together than the gap, and never a HEAD.

    python tests/gentle_tests.py
"""
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

GAP = 0.3
os.environ['LIBRECRAWL_MIN_GAP'] = str(GAP)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.crawler import WebCrawler  # noqa: E402

SEEN = []


class Site(BaseHTTPRequestHandler):
    def _answer(self, body=True):
        SEEN.append((time.monotonic(), self.command, self.path))
        if self.path.startswith('/moved'):
            self.send_response(302)
            self.send_header('Location', '/landed' + self.path[6:])
            self.end_headers()
            return
        found = self.path not in ('/robots.txt', '/sitemap.xml', '/sitemap_index.xml')
        self.send_response(200 if found else 404)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        if body:
            pages = ''.join(f'<a href="/page{n}">p</a><a href="/moved{n}">m</a><img src="/pic{n}.png">' for n in range(4))
            self.wfile.write(f'<html><title>{self.path}</title><body>{pages}</body></html>'.encode())

    def do_GET(self):
        self._answer()

    def do_HEAD(self):
        self._answer(body=False)

    def log_message(self, *args):
        pass


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    crawler = WebCrawler()
    # Settings asking for speed must not win over the gap.
    crawler.update_config({'delay': 0, 'concurrency': 5, 'max_urls': 12, 'max_depth': 3, 'enable_javascript': True})
    crawler.start_crawl(f'http://127.0.0.1:{server.server_port}/')
    limit = time.time() + 45
    while crawler.is_running and time.time() < limit:
        time.sleep(0.1)
    server.shutdown()

    times = [seen[0] for seen in SEEN]
    gaps = [after - before for before, after in zip(times, times[1:])]
    checks = {
        'the crawl finished': not crawler.is_running,
        'pages and redirects were fetched': any(p.startswith('/landed') for _, _, p in SEEN) and len(SEEN) > 8,
        'no HEAD was sent': all(method == 'GET' for _, method, _ in SEEN),
        'no two requests were closer than the gap': min(gaps) >= GAP * 0.9,
    }
    for name, passed in checks.items():
        print('PASS' if passed else 'FAIL', name)
    print(f'{len(SEEN)} requests, smallest gap {min(gaps):.3f}s, HEAD {sum(m == "HEAD" for _, m, _ in SEEN)}')
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == '__main__':
    main()

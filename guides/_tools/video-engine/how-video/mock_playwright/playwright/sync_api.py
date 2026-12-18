# Fake Playwright for a dry run of film.py without a browser: each screenshot is a plain frame with the scene id, and every
# action (goto, click, hover, type, key, eval) is written to the JSON file named by MOCKLOG.  Use: PYTHONPATH=mock_playwright
import json, os
from PIL import Image, ImageDraw
LOG = []
class _KB:
    def press(self, k): LOG.append(["key", k])
class _Page:
    def __init__(s, viewport, **kw): s.vp = viewport; s.url = ""; s.keyboard = _KB(); s.n = 0
    def goto(s, url, **kw): s.url = url; LOG.append(["goto", url])
    def wait_for_timeout(s, ms): pass
    def click(s, sel): LOG.append(["click", sel])
    def hover(s, sel): LOG.append(["hover", sel])
    def fill(s, sel, v): LOG.append(["fill", sel, v])
    def type(s, sel, t, delay=0): LOG.append(["type", sel, t])
    def evaluate(s, js, arg=None): LOG.append(["eval", (arg if arg is not None else js[:40])])
    def screenshot(s, path):
        im = Image.new("RGB", (s.vp["width"], s.vp["height"]), (240, 244, 250))
        ImageDraw.Draw(im).text((40, 40), f"{os.path.basename(os.path.dirname(path))} {s.n}", fill=(0, 0, 0))
        im.save(path); s.n += 1
class _Br:
    def new_page(s, viewport, **kw): return _Page(viewport, **kw)
    def close(s): json.dump(LOG, open(os.environ["MOCKLOG"], "w"), ensure_ascii=False, indent=0)
class _Chromium:
    def launch(s, **kw): return _Br()
class _P:
    chromium = _Chromium()
    def __enter__(s): return s
    def __exit__(s, *a): pass
def sync_playwright(): return _P()

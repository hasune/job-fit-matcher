"""README 스크린샷·GIF 재생성 (가상 데이터).
사용: uv run jobfit preview-mail && uv run --no-project --with playwright --with pillow python scripts/screenshots.py data/sample_digest.html docs/images
Google Chrome 필요(한글 시스템 폰트 렌더링).
"""
import os
import sys
from playwright.sync_api import sync_playwright
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 720, "height": 900}, device_scale_factor=2)
    pg.goto(f"file://{os.path.abspath(src)}")
    pg.screenshot(path=f"{out}/briefing-full.png", full_page=True)
    m = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    m.goto(f"file://{os.path.abspath(src)}")
    m.screenshot(path=f"{out}/mobile-full.png", full_page=True)
    b.close()
im = Image.open(f"{out}/briefing-full.png")
im.crop((0, 0, im.width, min(im.height, 2 * 1330))).save(f"{out}/briefing.png", optimize=True)
mi = Image.open(f"{out}/mobile-full.png")
mi.crop((0, 0, mi.width, min(mi.height, 2 * 844))).save(f"{out}/mobile.png", optimize=True)
# 스크롤 GIF (데스크톱, 1x 해상도로 축소)
W = im.width // 2
small = im.resize((W, im.height // 2))
frames, H, step = [], 720, 90
for y in list(range(0, max(1, small.height - H), step)) + [small.height - H]:
    frames.append(small.crop((0, y, W, y + H)).convert("P", palette=Image.ADAPTIVE, colors=128))
frames[0].save(f"{out}/briefing-scroll.gif", save_all=True, append_images=frames[1:] + [frames[-1]] * 6,
               duration=[1600] + [140] * (len(frames) - 1) + [400] * 6, loop=0, optimize=True)

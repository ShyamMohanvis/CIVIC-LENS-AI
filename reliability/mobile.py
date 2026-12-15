from pathlib import Path
import sys
sys.path.append(str(Path('../CivicLensAI_Research_Excellence_V5/prototype/.venv/Lib/site-packages').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 p=b.new_page(viewport=dict(width=360,height=740),has_touch=True,is_mobile=True)
 p.goto(Path('reliability/review.html').resolve().as_uri())
 p.wait_for_function('document.getElementById("photo").naturalWidth>0')
 assert p.locator('#category option').count()==9
 p.locator('#next').tap()
 assert p.locator('#progress').inner_text().startswith('2 of 35')
 print('blind page loaded, navigation passed')
 p.goto('http://localhost:5173/admin')
 p.wait_for_url('**/login*',timeout=10000)
 print('guest admin protected',p.url)
 b.close()

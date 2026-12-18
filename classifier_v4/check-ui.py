from pathlib import Path
import sys,requests,time
from PIL import Image,ImageChops
sys.path.append(str(Path('../CivicLensAI_Research_Excellence_V5/prototype/.venv/Lib/site-packages').resolve()))
from playwright.sync_api import sync_playwright
with sync_playwright() as pl:
 b=pl.chromium.launch(channel='chrome')
 p=b.new_page(viewport={'width':1280,'height':900})
 p.goto('http://localhost:5173/',wait_until='networkidle');p.screenshot(path='classifier_v4/home.png',animations='disabled')
 print('homepage difference',ImageChops.difference(*[Image.open(k).convert('RGB') for k in ['classifier_v4/home.png','../LeanKit913/review/githome.png']]).getbbox())
 p.goto(Path('classifier_v4/review.html').resolve().as_uri())
 p.locator('#query').fill('n96')
 card=p.locator('article').first
 card.locator('select').first.select_option('pothole')
 card.locator('input').first.fill('test-site')
 card.locator('input').last.fill('fixture only')
 for v in ['approve','reject','pending']:card.locator('select').last.select_option(v)
 with p.expect_download() as d:p.locator('#save').click()
 assert d.value.suggested_filename=='annotations.json'
 print('review controls passed')
 b.close()
for i in range(2):
 t=time.monotonic()
 r=requests.post('http://localhost:5000/api/complaints/classify',files={'image':('fixture.jpg',Path('classifier_v3/photos/44c4f1a9079257ce882c598e63a60ea1fa3b6a7f1db003e5042de143d37a8018').read_bytes(),'image/jpeg')})
 print('preview',r.status_code,r.json().get('status'),time.monotonic()-t)

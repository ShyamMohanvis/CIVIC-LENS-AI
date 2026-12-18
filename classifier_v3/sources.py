import requests,concurrent.futures
def get(x):
 try:
  a=requests.get(x,timeout=15);print(x[:70],a.status_code,len(a.content))
  if a.ok:open('commons'+str(urls.index(x))+'.json','wb').write(a.content)
 except Exception as e:print(type(e).__name__)
urls=['https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch=file%3Aopen%20manhole&gsrnamespace=6&prop=imageinfo&iiprop=url%7Cextmetadata&format=json','https://api.openverse.org/v1/images/?q=open%20manhole&license=by,cc0&page_size=30','https://api.openverse.org/v1/images/?q=burst%20water%20main&license=by,cc0','https://api.openverse.org/v1/images/?q=damaged%20street%20light&license=by,cc0','https://api.openverse.org/v1/images/?q=covered%20manhole&license=by,cc0']
with concurrent.futures.ThreadPoolExecutor(3) as e:list(e.map(get,urls))

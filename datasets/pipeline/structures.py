from get_community import *
meta=read('structures4023.meta')
f=meta['files'][0]['content_details']
print(str(meta['data_licence'])[-170:])
u=Partial('structures',f['download_url'],f['size'])
if not P('structures.tail').exists():P('structures.tail').write_bytes(u.get(u.N-65536,65536))
z=zipfile.ZipFile(u)
if __name__=='__main__':
 print(len(z.infolist()),collections.Counter(P(i).suffix for i in z.namelist()).most_common(10))
 print(z.namelist()[:4]);print(u.member(next(i for i in z.infolist()if i.filename.endswith('.xml')))[:500])

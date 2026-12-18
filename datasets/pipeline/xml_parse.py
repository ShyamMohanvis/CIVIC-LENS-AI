from structures import *
assert meta['data_licence']['short_name']=='CC BY 4.0'
xml=[i for i in z.infolist() if i.filename.endswith('.xml')]
lo=xml[0].header_offset
raw=span(u,lo,xml[-1].header_offset+xml[-1].compress_size+250)
a=[]
for i in xml:
 b=unpack(raw,i,lo);r=ET.fromstring(b)
 if r.findtext('size/width')!='416' or r.findtext('size/height')!='416':continue
 boxes=[]
 for v in r.findall('object'):
  x,y,X,Y=[int(v.findtext('bndbox/'+t))for t in ('xmin','ymin','xmax','ymax')]
  if min(x,y)<0 or max(X,Y)>416 or X<=x or Y<=y:break
  boxes.append([v.findtext('name'),*box((x+X)/832,(y+Y)/832,(X-x)/416,(Y-y)/416)])
 else:
  if boxes:a.append(dict(file=r.findtext('filename'),xml=i.filename,sha_xml=hashb(b),rects=boxes))
save('struct_labels.json',a)
print(len(a),collections.Counter(b[0]for r in a for b in r['rects']).most_common(15))

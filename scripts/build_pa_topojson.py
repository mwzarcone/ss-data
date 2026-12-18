import json, sys
topo=json.load(open(sys.argv[1]))
geoms=[g for g in topo['objects']['counties']['geometries'] if str(g['id']).startswith('42')]
used=set()
def walk(a):
    if isinstance(a,int): used.add(a if a>=0 else ~a)
    else:
        for x in a: walk(x)
for g in geoms: walk(g['arcs'])
order=sorted(used); remap={o:i for i,o in enumerate(order)}
def rm(a):
    if isinstance(a,int): return remap[a] if a>=0 else ~remap[~a]
    return [rm(x) for x in a]
out={'type':'Topology','transform':topo['transform'],
     'objects':{'counties':{'type':'GeometryCollection','geometries':[
        {'type':g['type'],'id':str(g['id']),'arcs':rm(g['arcs'])} for g in geoms]}},
     'arcs':[topo['arcs'][o] for o in order]}
json.dump(out,open(sys.argv[2],'w'),separators=(',',':'))
print(len(geoms),'counties',len(order),'arcs')

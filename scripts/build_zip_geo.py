"""Build one file per county with ZIP (ZCTA) boundaries and SSA ZIP data: docs/data/zips/<county FIPS>.json

Usage:
  python scripts/build_zip_geo.py <cb_2020_us_zcta520_500k.shp> <tab20_zcta520_county20_natl.txt> <zips.json> docs/data/zips

Inputs (Census Bureau, 2020):
  https://www2.census.gov/geo/tiger/GENZ2020/shp/cb_2020_us_zcta520_500k.zip   (unzip; pass the .shp)
  https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt
  zips.json comes from scripts/build_oasdi_zip_data.py.
Needs Node (npx mapshaper) to simplify the shapes.

A ZIP area goes in a county's file when at least 2% of its land is in that county, or that county holds most
of its land ("home" county, flagged p=1). The page ranks only home-county ZIPs and fades the rest.
"""
import csv, json, os, subprocess, sys, tempfile
from collections import defaultdict

shp, rel, zips_path, outdir = sys.argv[1:5]
MIN_SHARE = 0.02

# 1. ZCTA -> PA county land overlaps
parts = defaultdict(dict)   # zcta -> {county: land_part}
land = {}
with open(rel, encoding='utf-8-sig') as f:
    for r in csv.DictReader(f, delimiter='|'):
        z, c = r['GEOID_ZCTA5_20'], r['GEOID_COUNTY_20']
        if not z or not c.startswith('42'):
            continue
        parts[z][c] = int(r['AREALAND_PART'] or 0)
        land[z] = int(r['AREALAND_ZCTA5_20'] or 0)
print('PA ZCTAs', len(parts))

# 2. simplify PA ZCTAs with mapshaper
tmp = tempfile.mkdtemp()
keys = os.path.join(tmp, 'pa.csv')
with open(keys, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['zcta', 'inpa']); [w.writerow([z, 1]) for z in parts]
topo_path = os.path.join(tmp, 'pa_zcta.json')
cmd = ['npx', '-y', 'mapshaper@0.8.16', '-i', shp,
       '-join', keys, 'keys=ZCTA5CE20,zcta', 'string-fields=zcta,ZCTA5CE20',
       '-filter', 'inpa == 1', '-filter-fields', 'ZCTA5CE20',
       '-simplify', '10%', 'weighted', 'keep-shapes',
       '-o', 'format=topojson', 'quantization=100000', topo_path]
subprocess.run(cmd, check=True, shell=(os.name == 'nt'))
topo = json.load(open(topo_path))
obj = next(iter(topo['objects'].values()))
geoms = {g['properties']['ZCTA5CE20']: g for g in obj['geometries']}
print('shapes', len(geoms))

# 3. split per county, attaching SSA data
Z = json.load(open(zips_path))
years = Z['years']

def arcs_of(a, acc):
    if isinstance(a, int):
        acc.add(a if a >= 0 else ~a)
    else:
        for x in a:
            arcs_of(x, acc)

def remap(a, m):
    if isinstance(a, int):
        return m[a] if a >= 0 else ~m[~a]
    return [remap(x, m) for x in a]

by_county = defaultdict(list)
for z, cs in parts.items():
    total = land[z] or sum(cs.values()) or 1
    home = max(cs, key=cs.get)
    for c, part in cs.items():
        if c == home or part / total >= MIN_SHARE:
            by_county[c].append((z, int(c == home), round(part / total, 3)))

os.makedirs(outdir, exist_ok=True)
mapped = set()
sizes = []
for c, items in sorted(by_county.items()):
    used = set()
    gs = []
    for z, home, share in items:
        g = geoms.get(z)
        if not g or 'arcs' not in g:
            continue
        arcs_of(g['arcs'], used)
        gs.append((z, home, share, g))
    order = sorted(used); m = {o: i for i, o in enumerate(order)}
    t = {'type': 'Topology', 'transform': topo['transform'],
         'objects': {'zips': {'type': 'GeometryCollection', 'geometries': [
             {'type': g['type'], 'id': z, 'properties': {'p': home, 's': share}, 'arcs': remap(g['arcs'], m)}
             for z, home, share, g in gs]}},
         'arcs': [topo['arcs'][o] for o in order]}
    data = {z: Z['zips'][z] for z, *_ in gs if z in Z['zips']}
    mapped.update(data)
    path = os.path.join(outdir, f'{c}.json')
    json.dump({'county': c, 'years': years, 'topo': t, 'data': data}, open(path, 'w'), separators=(',', ':'))
    sizes.append((os.path.getsize(path), c))

unmapped = sorted(set(Z['zips']) - mapped)
last = len(years) - 1
lost = sum(Z['zips'][z]['n']['tot'][last] or 0 for z in unmapped)
print('county files', len(sizes), 'largest', sorted(sizes)[-3:], 'total bytes', sum(s for s, _ in sizes))
print('SSA ZIPs without a ZIP area (PO boxes, unique ZIPs):', len(unmapped), f'beneficiaries {years[last]}:', lost)
json.dump({'years': years, 'unmapped': unmapped, 'unmapped_beneficiaries_last_year': lost},
          open(os.path.join(outdir, '_unmapped.json'), 'w'), separators=(',', ':'))

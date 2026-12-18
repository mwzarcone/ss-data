"""Extract ZIP-level counts and amounts from SSA "OASDI Beneficiaries by State and ZIP" workbooks.

Usage: python scripts/build_oasdi_zip_data.py data-files/OASDI-ZIP <out.json>
Reads files named "OASDI Beneficiaries by State and ZIP, YYYY, Pennsylvania.xlsx" (one sheet, ZIPs grouped
under SSA field offices). Writes {"years": [...], "zips": {zip: {"n": {...}, "a": {...}}}} with one value per year
(null when the ZIP is absent that year). Used as input to scripts/build_zip_geo.py.

Columns per ZIP row: total, retired workers, disabled workers, widow(er)s and parents, spouses, children,
monthly benefits (thousands of $) for all, retired workers, widow(er)s and parents, and number aged 65 or older.
"""
import openpyxl, sys, glob, os, re, json

d, out = sys.argv[1], sys.argv[2]
PATTERN = 'OASDI Beneficiaries by State and ZIP, *, Pennsylvania.xlsx'
N = ['tot', 'ret', 'dis', 'wid', 'sp', 'ch']
A = ['tot', 'ret', 'wid']

files = sorted(glob.glob(os.path.join(d, PATTERN)))
if not files:
    sys.exit(f'No files matching "{PATTERN}" in {d}')

per_year, years, issues = {}, [], []
for f in files:
    yr = int(re.search(r'(\d{4}), Penn', f).group(1))
    ws = openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets[0]
    rows = {}
    for row in ws.iter_rows(values_only=True):
        cells = list(row)
        # the ZIP sits in the first non-empty cell of the row
        k = next((i for i, c in enumerate(cells[:3]) if c is not None), None)
        if k is None:
            continue
        z = str(cells[k]).strip()
        if not re.fullmatch(r'\d{5}', z):
            continue
        vals = cells[3:13]  # values always start in column D, whatever column holds the ZIP
        clean = []
        for v in vals:
            if isinstance(v, (int, float)):
                clean.append(int(v))
            else:
                clean.append(None)
                issues.append(f'{yr} {z}: non-numeric {v!r}')
        rec = {'n': dict(zip(N, clean[:6])), 'a': dict(zip(A, clean[6:9])), 'n65': clean[9]}
        rec['n']['a65'] = rec.pop('n65')
        if z in rows:  # same ZIP listed under two field offices: add them
            issues.append(f'{yr} {z}: listed twice, summed')
            for kk in ('n', 'a'):
                for f2, v in rec[kk].items():
                    a, b = rows[z][kk][f2], v
                    rows[z][kk][f2] = None if a is None or b is None else a + b
        else:
            rows[z] = rec
    per_year[yr] = rows
    years.append(yr)

all_zips = sorted(set().union(*per_year.values()))
NN = N + ['a65']
data = {'years': years, 'zips': {}}
for z in all_zips:
    data['zips'][z] = {
        'n': {k: [per_year[y].get(z, {}).get('n', {}).get(k) for y in years] for k in NN},
        'a': {k: [per_year[y].get(z, {}).get('a', {}).get(k) for y in years] for k in A},
    }
json.dump(data, open(out, 'w'), separators=(',', ':'))
print('years', years, 'zips', len(all_zips))
for y in years:
    print(y, 'zip rows', len(per_year[y]), 'sum total', sum(r['n']['tot'] or 0 for r in per_year[y].values()))
print(len(issues), 'issues'); print('\n'.join(issues[:20]))

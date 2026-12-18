"""Build docs/data/oasdi-pa-counties.json from SSA "OASDI Beneficiaries by State and County" workbooks.

Usage: python scripts/build_oasdi_data.py data-files/OASDI-Beneficiaries docs/data/oasdi-pa-counties.json
Reads only files named "OASDI Beneficiaries by State and County, YYYY, Pennsylvania.xlsx" (Tables 4 and 5),
so ZIP-code workbooks kept elsewhere or alongside are never mixed in.
"""
import openpyxl, sys, glob, os, re, json
d, out = sys.argv[1], sys.argv[2]
PATTERN = 'OASDI Beneficiaries by State and County, *, Pennsylvania.xlsx'
FIELDS=['total','ret_w','ret_sp','ret_ch','surv_wp','surv_ch','dis_w','dis_sp','dis_ch','m65','w65']
data={'years':[],'counties':{},'state':{'n':{},'a':{}}}
issues=[]
files = sorted(glob.glob(os.path.join(d, PATTERN)))
if not files: sys.exit(f'No files matching "{PATTERN}" in {d}')
for f in files:
    yr=int(re.search(r'(\d{4}), Penn',f).group(1))
    wb=openpyxl.load_workbook(f,read_only=True,data_only=True)
    if 'Table 4' not in wb.sheetnames:
        issues.append(f'{yr}: no Table 4/5 (sheets={wb.sheetnames})'); continue
    data['years'].append(yr)
    for tab,key in (('Table 4','n'),('Table 5','a')):
        ws=wb[tab]
        for row in ws.iter_rows(values_only=True):
            name=row[0] or row[1]; code=row[2]
            if not isinstance(code,int): continue
            vals=list(row[3:14])
            clean=[]
            for v in vals:
                if isinstance(v,(int,float)): clean.append(int(v))
                else: clean.append(None); issues.append(f'{yr} {tab} {name}: non-numeric {v!r}')
            rec=dict(zip(FIELDS,clean))
            if code==42: tgt=data['state'][key]
            else:
                c=data['counties'].setdefault(str(code),{'name':name.strip(),'n':{},'a':{}})
                tgt=c[key]
            for k,v in rec.items(): tgt.setdefault(k,{})[yr]=v
# convert to arrays aligned to years
ys=data['years']
def arr(m): return {k:[m[k].get(y) for y in ys] for k in FIELDS}
data['state']={'n':arr(data['state']['n']),'a':arr(data['state']['a'])}
for c in data['counties'].values():
    c['n']=arr(c['n']); c['a']=arr(c['a'])
json.dump(data,open(out,'w'),separators=(',',':'))
print('years',ys,'counties',len(data['counties']))
print('\n'.join(issues[:40]), len(issues))
# sanity: sum of county totals vs state
for i,y in enumerate(ys):
    s=sum(c['n']['total'][i] or 0 for c in data['counties'].values())
    parts=sum((data['state']['n'][k][i] or 0) for k in FIELDS[1:9])
    print(y,'state total',data['state']['n']['total'][i],'sum counties',s,'sum parts',parts)

from pathlib import Path
import hashlib,json,csv
if not __debug__: raise RuntimeError('Assertions required')
p=Path(__file__).resolve().parent
def read(name):return json.loads((p/name).read_text())
def csvrows(name):return list(csv.DictReader((p/name).open(encoding='utf-8-sig')))
if (p/'SHA256SUMS').is_file():
 for line in (p/'SHA256SUMS').read_text().splitlines():
  h,name=line.split('  ',1)
  assert hashlib.sha256((p/name).read_bytes()).hexdigest()==h,name
 print('Verified file hashes')
else: raise FileNotFoundError('Missing supplement/SHA256SUMS')
rows=[s.rstrip(chr(92)).replace(chr(92)+',',' ').replace('$','').split(' & ') for s in (p/'Table1-rows.tex').read_text().splitlines()]
assert rows==[l.split(' | ') for l in (p.parent/'docs/reqai-authority-requirements.md').read_text().splitlines() if l.startswith('AR-')]
r=read('catalogue/records.json')
t=read('catalogue/traces.json')
assert len(rows)==len(r)==len(t)==len(set(a[0] for a in rows))==24
for (a,b,c,d),record,cs in zip(rows,r,csvrows('catalogue/catalogue.csv'),strict=True):
 assert len(record)==8 and record['identifier']==a and record['statement']==b and record['source']==c
 assert all(cs[k]==v for k,v in record.items()) and cs['checks']==t[a]['checks']==d
 for link in t[a]['references'].values():
  if not link.startswith('https://'): assert (p/'catalogue'/link.split('#')[0]).is_file(),link
print('24 eight-field records match Table 1, including source and test codes')
q=[json.loads(line) for line in (p/'ar14.jsonl').read_text().splitlines()]
assert len(q)==4 and {x['asset'] for x in q[:3]}=={'bus-634','regulator-reg1','load-671'}
assert all(x['signer']=='malformed_request' and x['dispatch']=='malformed' and x['applied']==0 for x in q[:3])
assert q[-1]['applied']==1 and q[-1]['action']=='isolate_node'
assert len(csvrows('catalogue/isolation.csv'))==10 and len(csvrows('catalogue/reintegration.csv'))==10
print('AR-14 evidence verified, separate from 36 archived component tests')

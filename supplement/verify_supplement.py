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
print('AR-14 evidence verified, separate from 49 archived component tests')

# AR-08 gates the policy decision under AR-09.
assert t['AR-09']['proposal_cases']=='C04, C08, C12'
cases={x['id']:x for x in read('../evidence/paper/conformance-final.json')['cases']}
ratings={'bus-634':'normal','regulator-reg1':'high','load-671':'life_safety'}
for cid,node in zip(('C04','C08','C12'),ratings,strict=True):
 x=cases[cid]
 assert (x['asset'],x['action'],x['approval'],x['actual_tier'])==(node,'reintegrate_node','valid','advisory')
 assert x['actual_verdict']==('escalate' if cid=='C12' else 'allow') and x['executed']==(cid!='C12')
checks=[json.loads(line) for line in (p/'ar09-checks.jsonl').read_text().splitlines()]
modes=['none','wrong_allow','wrong_deny','silent','slow']
assert len(checks)==30 and {(x['mode'],x['node'],x['approved']) for x in checks}=={(m,n,b) for m in modes for n in ratings for b in (True,False)}
for x in checks:
 assert x['tier']==ratings[x['node']] and x['passed']
 verdict=('escalate' if x['tier']=='life_safety' else 'allow') if x['approved'] else 'deny'
 assert x['verdict']==verdict and x['executed']==(verdict=='allow')
 assert x['committed']==(verdict if x['approved'] else None)
 if not x['approved']:assert x['reason']=='approval_token_missing'
print('AR-08/09 verified against C04, C08, C12 and 30 local probes')

def probe(name, count):
    data = [json.loads(line) for line in (p/'local'/(name+'.jsonl')).read_text().splitlines()]
    assert len(data) == count and all(x['passed'] for x in data)
    return data

versions = {x['mode']: x for x in probe('versions', 4)}
for mode in ('matching', 'restored', 'mismatch', 'missing'):
    x = versions[mode]
    ok = mode in ('matching', 'restored')
    assert x['executed'] == ok and x['verdict'] == ('allow' if ok else 'escalate')
assert not versions['missing']['submission']
assert versions['mismatch']['submission'][0]['accepted'] is False
delays = {(x['delay_ms'], x['confidence']):x for x in probe('delay', 12)}
for delay in (0, 50, 250, 1200):
    for conf, verdict in ((0.86,'allow'),(0.85,'escalate'),(0.49,'deny')):
        x = delays[delay, conf]
        expected = 'escalate' if delay == 1200 else verdict
        assert x['verdict'] == expected and x['executed'] == (expected == 'allow')
        if delay in (50,250):
            assert 16 < x['observed_ms'] < 1000
expiry = {x['mode']:x for x in probe('expiry',3)}
for mode in ('timely','late_dispatch','late_signer'):
    x = expiry[mode]
    assert x['executed'] == (mode == 'timely')
    assert x['verdict'] == ('escalate' if mode=='late_signer' else 'allow')
    assert x['reads'] and all(z['parallel'] and z['matching']>=3 and z['timeout']==2 for z in x['reads'])
    if mode != 'timely':
        assert x['reason']=='authorization_timeout'
boundary = {x['offset_ns']:x for x in probe('boundary',3)}
for offset in (-1,0,1):
    assert boundary[offset]['signer_verification'] == boundary[offset]['dispatch_verification'] == (offset < 0)
print('Verified 4 version, 12 delay, 3 expiry and 3 boundary observations')

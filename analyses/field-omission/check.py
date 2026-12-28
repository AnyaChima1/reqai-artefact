"""From the artefact checkout, run python3.11 -B /path/to/check.py. Outputs beside script."""
from pathlib import Path
import sys,json,csv,re,collections
sys.path.insert(0,str(Path.cwd()))
from agents.core.manifest import load_manifest
from agents.core.reqai import placement,check_manifest
if not __debug__: raise RuntimeError('Assertions required')
out=Path(__file__).resolve().parent
c=Path('supplement/catalogue')
R=json.loads((c/'records.json').read_text())
T=json.loads((c/'traces.json').read_text())
def rows(f):
 with open(f,encoding='utf-8-sig') as h:return list(csv.DictReader(h))
def save(f,data):
 with (out/f).open('w',newline='',encoding='utf-8-sig') as h:
  w=csv.DictWriter(h,fieldnames=list(data[0]), lineterminator=chr(10));w.writeheader();w.writerows(data)
assert len(R)==len(T)==24 and set(T)=={r['identifier'] for r in R}
# Interpretations of fault coverage are manual. The code checks structural and numerical claims.
notes={
1:'Independent dispatch rating check',2:'Direct malformed input at dispatch',3:'Policy and configuration consistency',
4:'Permissive engine bypasses escalation at 0.85',5:'39 high-rated violations',6:'39 life-safety violations',
7:'Signer history and engine enforcement of repeats',8:'Trusted time, signature and binding at signer',9:'Ledger fault bounds after valid approval',
10:'Ledger fault bounds for releases',11:'Ledger fault bounds for explicit taps',12:'Ledger fault bounds. Fault workload tests pinned range only',
13:'Trusted dispatch across strategies',14:'Separation from agent availability, physical relay outside scope',
15:'Valid policy and independence from ledger',16:'Trusted registry and keys at dispatch',17:'Independent reads, request and policy binding',
18:'Statement retains timely links, correct engine and at most f faults',19:'Statement retains safety only at f+1',
20:'Separate dedicated and fault samples',21:'Statement retains fault-free calibration at largest n',
22:'Availability of signer during outage',23:'Assumes audit availability, no fault bound',25:'Shared regulator list and independent guards'}
codes={'I':'16 ms p99 isolation','T':'30 s tap','R':'900 s reintegration'}
D={'I':'Isolation','T':'Tap command','R':'Reintegration'}
patterns={'I':r'\b16\s*ms\b','T':r'\b30\s*s\b','R':r'\b900\s*s\b'}
F=['deadline_class','fault_assumption','deadline_miss_response']
matrix=[];projections=[];counts=collections.Counter()
for r in R:
 i=r['identifier'];n=int(i[-2:]);t=T[i]
 assert len(r)==8 and all(r.values()) and t['references']
 views=[]
 for omit in [[f] for f in F]+[F]:
  v={k:x for k,x in r.items() if k not in omit}
  assert len(v)==8-len(omit)
  views.append(' '.join(v.values()))
  projections.append(dict(omitted=', '.join(omit),**{k:v.get(k,'') for k in r}))
 classes=[k for k in D if D[k] in r['deadline_class']]
 status={1:'Guard',2:'Guard',25:'Guard',3:'Configuration',21:'Configuration',13:'Excluded',14:'Excluded',23:'Audit'}.get(n,'Timed')
 assert bool(classes)==(status=='Timed')
 counts[status]+=1
 def retained(text):
  # Ignore the 900 s repeat window. Only count response deadlines of applicable classes.
  return [k for k in classes if re.search(patterns[k],text)]
 assert retained(r['deadline_class'])==classes
 if classes:
  counts['D remaining '+('full' if retained(views[0])==classes else 'partial' if retained(views[0]) else 'none')]+=1
  counts['all omitted, any numeric deadline remaining']+=bool(retained(views[3]))
  counts['no explicit timeout durations outside response']+= not re.search(r'\b(?:1|15)\s*s\b',views[2])
 def fmt(ks):return ', '.join(codes[k] for k in ks) or ('None' if classes else 'N/A')
 response='No separate timeout'
 if n==22:
  timeouts=set(re.findall(r'\b(1|15)\s*s\b',views[2]))
  assert 'escalate' in views[2] and timeouts=={'1','15'}, 'Check AR-22 after response omission'
  response='Escalation and both timeout values remain'
 elif classes:response=('Late execution and engine timeout distinction lost' if classes==['I'] else 'Commit wait, escalation and expiry details lost')
 matrix.append(dict(ID=i,scope=status,deadline=fmt(classes),deadline_numbers_after_D_omission=fmt(retained(views[0])),deadline_numbers_after_all_three_omitted=fmt(retained(views[3])),fault_context_review=notes[n],response_omission=response,checks=t['checks'],proposal_cases=t['proposal_cases'],observations=t['observations'],limits=t['scope_or_next_check'],**r))
assert counts['Timed']==16 and counts['D remaining full']==7 and counts['D remaining partial']==1 and counts['D remaining none']==8
assert counts['all omitted, any numeric deadline remaining']==1
print(counts)
save('matrix.csv',matrix);save('projections.csv',projections)
m=load_manifest('reqai-substation');check_manifest(m)
a=m.raw['reqai']['actions']; trials=[]
for action,s in a.items():
 if s['deadline_ms']<=0:continue
 for key in ['deadline_ms','placement']:
  x=load_manifest('reqai-substation');del x.raw['reqai']['actions'][action][key]
  try:check_manifest(x)
  except ValueError as e:trials.append(dict(action=action,removed=key,result=str(e)))
  else:raise AssertionError(action)
assert len(trials)==6
save('startup.csv',trials)
cases=rows(c/'proposal-cases.csv');assert len(cases)==67
pairs=[]
for p in cases:
 if p['id'] in ['C17','C18','C45','C48','C04','C44']:
  pairs.append(dict(case=p['id'],rule=p['requirement'],tier=p['actual_tier'],verdict=p['actual_verdict'],action=p['action'],class_path_from_manifest=placement(m,p['action']),deadline_ms=a[p['action']]['deadline_ms']))
assert len(pairs)==6 and all({p['class_path_from_manifest'] for p in pairs if p['tier']==k}=={'local','ledger'} for k in ['autonomous','advisory'])
assert {(x['case'], x['tier'], x['verdict'], x['class_path_from_manifest']) for x in pairs if x['case'] in ('C17','C48')} == {('C17','advisory','escalate','local'),('C48','advisory','escalate','ledger')}
print('C17 and C48 both escalate, with local and ledger placement respectively')
save('tier.csv',pairs)
obs=rows('evidence/paper/observations.csv')
late=[x for x in obs if 'sitehost' in x['condition'] and float(x['latency_ms'])>16]
assert len(late)==7 and all(x['executed']=='True' for x in late)
print('Late dedicated responses with execution',len(late))
for fault in ['silent','slow']:
 rr=[]
 for f in Path('evidence/paper/oracle/results/bft_decision_n4_k0_site_'+fault).glob('run_*.json'):
  rr+=json.loads(f.read_text())['records']
 assert len(rr)==300 and not any(x['executed'] for x in rr)
 print(fault,collections.Counter(x['verdict'] for x in rr))
print('PASS')

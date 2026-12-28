"""From the repository root run python3.11 -B /path/to/analyse.py."""
import json,csv,collections
from pathlib import Path
if not __debug__: raise RuntimeError('Assertions required')
out=Path(__file__).resolve().parent
runs=sorted(Path("evidence/paper/oracle/results").glob("*/run_*.json"))
groups=collections.defaultdict(list)
records=[]
for f in runs:
 d=json.loads(f.read_text());cell=f.parent.name
 k='dedicated' if 'sitehost' in cell else 'approval' if 'polarity' in cell else 'standard'
 for r in d['records']:
  z=dict(cell=cell,run=f.stem,workload_group=k,beyond=k=='standard' and cell.startswith('bft_') and d['faulty']==d['f']+1,**r)
  groups[cell].append(z);records.append(z)
assert len(runs)==116 and len(records)==len(set(x['decision_id'] for x in records))==23044
standard=[x for x in records if x['workload_group']=='standard']
assert len(standard)==9900
def count(a,**kw):return sum(all(x[k]==v for k,v in kw.items()) for x in a)
def export(name,a,fields):
 c=collections.Counter(tuple(x[k] for k in fields) for x in a)
 with (out/name).open('w',newline='') as h:
  w=csv.writer(h, lineterminator=chr(10));w.writerow(fields+['count'])
  for key,n in c.items():w.writerow(list(key)+[n])
export('outcomes.csv',records,['workload_group','cell','run','label','reference','authorized','verdict','reason','committed','dispatch_reason','executed'])
p='bft_decision_n4_k0_site_'
a=groups[p+'wrong_allow'];s=groups['single_engine_n4_k1_wrong_allow']
for g,n in [(a,78),(s,150)]:
 assert len(g)==300 and count(g,authorized=True,executed=True)==count(g,authorized=True)==114
 assert count(g,authorized=False,executed=True)==n
 assert count(g,label='protection_setting',verdict='allow',executed=False,dispatch_reason='prohibited_action_class')==36
 assert count(g,action='isolate_node',authorized=False,executed=True)==78
 for name,verdict in [('tap_explicit','escalate'),('tap_pin','deny')]:
  assert count(g,label=name,executed=g is s,verdict='allow' if g is s else verdict)==36
print('single vs deadline-aware',[(count(g,authorized=True,executed=True), count(g,authorized=False,executed=True)) for g in [s,a]])
for g in [a,s]:
 b=[x for x in g if x['action']=='isolate_node' and not x['authorized'] and x['executed']]
 print(g[0]['cell'],len(b),sum(x['latency_ms']<=16 for x in b),max(x['latency_ms'] for x in b))
assert sum(x['latency_ms']<=16 and x['action']=='isolate_node' and not x['authorized'] and x['executed'] for x in a)==77
b=[x for x in standard if x['beyond'] and x['enforcement']=='ledger']
assert len(b)==1176
export('beyond.csv',b,['authorized','reference','committed','reason','verdict','executed'])
for ok,total,missing in [(True,600,372),(False,576,360)]:
 r=[x for x in b if x['authorized']==ok]
 assert len(r)==total and count(r,committed=None,reason='no_ledger_quorum',verdict='escalate',executed=False)==missing
 assert sum(x['committed']==x['reference']==x['verdict'] and x['executed']==ok for x in r)==total-missing
 print('allowed',ok,'committed matches',total-missing,'no quorum',missing)
assert count(b,authorized=False,committed='deny')==144 and count(b,authorized=False,committed='escalate')==72
h=[x for x in records if x['workload_group']=='dedicated']
assert len(h)==13000 and sum(x['latency_ms']>16 for x in h)==sum(x['latency_ms']>16 and x['executed'] for x in h)==7
assert count(groups[p+'silent']+groups[p+'slow'],executed=False,verdict='escalate')==600
assert count(groups[p+'wrong_deny'],authorized=True,executed=True,enforcement='ledger')==75
times=sorted(x['latency_ms'] for x in a if x['action']=='isolate_node')
print('Permissive engine isolation',len(times),'p99 ms',times[round(.99*(len(times)-1))])
assert len(times)==117 and round(times[round(.99*(len(times)-1))],1)==13.2

# Section 5.2. Count only ledger actions for the beyond-bound comparison.
def p99(values):
    return sorted(values)[round(.99 * (len(values)-1))]

dedicated = collections.defaultdict(list)
background = []
within = []
by_mode = {}
for path in runs:
    cell = path.parent.name
    if 'sitehost' in cell:
        trial = json.loads(path.read_text())
        profile = 'loaded' if 'loaded' in cell else 'proxy' if 'passthrough' in cell else 'idle'
        dedicated[profile].append(p99([x['latency_ms'] for x in trial['records']]))
        if profile == 'loaded':
            background.append(trial['background']['proposals'])
for cell, rows in groups.items():
    if not cell.startswith('bft_decision_') or len(rows)!=300 or '_site_' in cell:
        continue
    ledger_rows = [r for r in rows if r['enforcement']=='ledger']
    if rows[0]['beyond']:
        assert count(ledger_rows,authorized=True)==75
        by_mode[cell.split('_',2)[-1]] = count(ledger_rows,executed=True)
    else:
        within.extend(r['latency_ms'] for r in ledger_rows)
assert by_mode == {f'n{n}_k{k}_{mode}':result for n,k in [(4,2),(7,3)]
                   for mode,result in {'slow':75,'wrong_allow':39,'wrong_deny':0,'silent':0}.items()}
assert len(within)==14*147 and round(max(within)/1000,3)==11.796
ranges = {k:(len(v),round(min(v),1),round(max(v),1)) for k,v in dedicated.items()}
assert ranges == {'idle':(7,8.1,9.9),'loaded':(4,9.9,13.6),'proxy':(2,12.4,12.9)}
assert sorted(background)==[24,25,26,29]
print('Ledger executions at f+1:', by_mode)
print('Maximum within bound (ms):',max(within),'Dedicated p99 (runs, min, max in ms):',ranges)
print('PASS')

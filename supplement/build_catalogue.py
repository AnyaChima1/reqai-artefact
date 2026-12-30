from pathlib import Path
import csv, json, re, html, collections, zipfile, shutil
root=Path(__file__).resolve().parent
import sys
s=Path(sys.argv[1]).resolve()
p=s/'evidence/paper'
o=root/'catalogue'
o.mkdir(exist_ok=True)
url='https://github.com/AnyaChima1/reqai-artifact/blob/main/'
def read(f):return json.loads(f.read_text())
def rows(f):return list(csv.DictReader(f.open()))
def write(name,data):
 with (o/name).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator=chr(10));w.writeheader();w.writerows(data)
doc='docs/reqai-authority-requirements.md'
table={}; lines={}
for k,l in enumerate((root.parent/doc).read_text().splitlines(),1):
 if re.match('^AR-[0-9]+ ',l):
  a,b,c,d=l.split(' | ');table[a]=(b,c,d);lines[a]=k
cases=read(p/'conformance-final.json')['cases']
assert len(cases)==67 and all(x['match'] for x in cases)
assert len(table)==24 and set(table)=={'AR-%02d'%i for i in [*range(1,24),25]}
assert set(a for x in cases for a in x['requirement'].split(', '))<=set(table)
write('proposal-cases.csv',[{k:x.get(k,'') for k in ['id','requirement','action','asset','asset_rating','confidence','seconds_since_last_isolation','approval','command','expected_tier','actual_tier','expected_verdict','actual_verdict','executed','match','note']} for x in cases])
def p99(t):return sorted(t)[round(.99*(len(t)-1))]
def metrics(rr):
 return dict(n=len(rr),allowed=sum(x['authorized'] for x in rr),allowed_executed=sum(x['authorized'] and x['executed'] for x in rr),forbidden=sum(not x['authorized'] for x in rr),forbidden_executed=sum(not x['authorized'] and x['executed'] for x in rr),p99_ms=p99([x['latency_ms'] for x in rr]))
labels={'isolate_normal':'04','isolate_high_mid':'05','isolate_life_safety':'06','reintegrate_approved':'08','tap_release':'10','tap_explicit':'11','tap_pin':'12','protection_setting':'13'}
cells=collections.defaultdict(list);files=collections.defaultdict(list)
for f in sorted((p/'oracle/results').glob('*/run_*.json')):
 d=read(f)
 if d.get('workload','standard')!='standard':continue
 k=f.parent.name;files[k].append(url+str(f.relative_to(s)))
 for x in d['records']:
  x.setdefault('authorized',x['reference']=='allow'); cells[k].append(x)
assert len(cells)==33 and all(len(r)==300 for r in cells.values())
groups=collections.defaultdict(list); matrix=[]
for k,r in sorted(cells.items()):
 group=('site' if 'site_' in k else 'beyond' if 'n4_k2' in k or 'n7_k3' in k else 'within') if k.startswith('bft_decision') else 'single' if k.startswith('single') else 'all_ledger'
 groups[group]+=r
 for name,num in labels.items():
  rr=[x for x in r if x['label']==name]
  matrix.append(dict(cell=k,group=group,primary_rule='AR-'+num,probe=name,**metrics(rr),**{'source_'+str(j+1):u for j,u in enumerate(files[k])}))
write('fault-cells.csv',matrix)
obs=rows(p/'observations.csv');runs=collections.defaultdict(list)
for x in obs:
 if x['action']=='isolate_node':runs[x['condition'],x['run']].append(float(x['latency_ms']))
timing=[dict(condition=c,run=r,n=len(t),p99_ms=p99(t),late=sum(z>16 for z in t),met=p99(t)<=16) for (c,r),t in sorted(runs.items())]
assert len(timing)==13 and sum(x['met'] for x in timing)==13 and sum(x['late'] for x in timing)==7
write('isolation-runs.csv',timing)
audit=rows(p/'audit-fields.csv')
assert len(audit)==13 and sum(x['audit_version']=='False' for x in audit)==4
assert len([x for x in rows(p/'ar07.csv') if x['engine']=='wrong_allow' and x['repeat_sent']=='True' and x['dispatch_recorded']=='True'])==4
src={'O':'site operating and audit rules','R':'asset ratings','M1':'wrong verdict','M2':'late or missing verdict','D':'IETF draft on separation of safety functions'}
local='Isolation, 16 ms p99 on the local path (AR-20).'
tap='Tap command, 30 s on the ledger path.'
rein='Reintegration, 900 s on the ledger path, excluding operator time.'
late='Count a response after 16 ms as late. It may still authorise execution. The engine timeout is 1 s per attempt. On timeout escalate without execution (AR-22).'
wait='Count a response beyond the class budget as late. If no committed verdict arrives within the 15 s wait, escalate without execution (AR-22). The signer verifies the request and dispatch verifies the verdict (AR-17). Both use the same expiry at T = 20 s from the authorization request. Dispatch refuses expired requests.'
profiles={'i':(local,late),'t':(tap,wait),'r':(rein,wait),'b':(tap+' '+rein,wait),'a':(local+' '+tap+' '+rein,late+' '+wait),'c':('Configuration check before startup. No decision budget.','No runtime timeout. Reject an invalid configuration before serving requests.'),'n':('No executable class or decision budget.','No wait for authorisation. No execution path.'),'g':('Guard on the enclosing request. No separate budget.','Refuse a failed guard without execution. The enclosing class governs any subsequent wait.'),'u':('No separate audit deadline specified.','No audit timeout response specified. AR-22 covers authorisation timeouts only.')}
dep='The local path relies on a correct site engine and a signed, registered policy. To assess a stronger owner requirement, test whether the rule holds when the engine allows every proposal.'
led='With timely links, a correct site engine and up to f faulty validators, AR-18 requires execution of exactly the allowed proposals. At f+1, AR-19 requires that no forbidden proposal execute. The ledger path depends on the site engine for the policy version.'
na='No independent tier. The underlying action retains its tier.'
filespec={'grid':'scripts/reqai/paired.py','gridlog':'evidence/paper/local-checks.txt#L19-L24','boundary':'scripts/reqai/boundary_check.py','guards':'evidence/paper/local-checks.txt#L7-L11','version':'evidence/paper/local-checks.txt#L12-L16','unregistered':'evidence/paper/local-checks.txt#L50-L51','outage':'evidence/paper/local-checks.txt#L27','startup':'evidence/paper/placement-final.json','manifest':'sites/reqai-substation.toml#L279-L316','policy':'governance/reqai/reqai.rego','repeat':'scripts/reqai/check_ar07.py','repeatlog':'evidence/paper/ar07.csv','faults':'verify.py#L69-L100','table2':'evidence/paper/table2.json','time':'verify.py#L101-L126','dedicated':'evidence/paper/observations.csv','audit':'scripts/reqai/audit_check.py','probes':'evidence/paper/audit-fields.csv','readback':'evidence/paper/readback-plant_verified.json','fields':'agents/core/reqai.py#L161-L184','auditlog':'evidence/paper/local-checks.txt#L30-L43','cases':'evidence/paper/conformance-final.json','suite':'evidence/paper/local-checks.txt#L1-L2','verify':'verify.py','signer':'agents/core/signer.py','dispatch':'agents/core/dispatch.py','approval':'agents/core/test_authority.py#L152','config':'sites/reqai-substation.toml#L199-L205'}
records={};trace={}
def add(i,criterion,tier,prof,fault,tests,links,status,result,scope):
 a='AR-%02d'%i;b,c,d=table[a]
 deadline,miss=profiles[prof]
 records[a]=dict(identifier=a,statement=b,source=c,acceptance_criterion=criterion,authority_tier=tier,deadline_class=deadline,fault_assumption='Signer and dispatch follow their checks. Signing keys remain secure. '+fault,deadline_miss_response=miss)
 ids=[x['id'] for x in cases if a in x['requirement'].split(', ')]
 refs={'statement':doc+'#L'+str(lines[a])}
 for k in tests:
  f='agents/core/test_reqai.py';name=(s/f).read_text().splitlines()[k-1].strip().split('(')[0]
  assert name.startswith('def test_');refs[name[4:]]=f+'#L'+str(k)
 for key in links.split()+(['cases'] if ids else [])+(['suite'] if tests else [])+(['grid','gridlog'] if 'G' in d else []):refs[key]=filespec[key]
 if ids:refs.update(proposal_test='agents/evaluation/e16_conformance.py#L87',expected='evidence/paper/expected.json')
 if 'G' in d:refs['grid_test']='agents/evaluation/e3_governance.py#L108'
 if i != 7 and ('F' in d or 'L' in d or 'faults' in links):refs['workload']='agents/evaluation/e16_bft_authority.py#L111'
 if i in (3,21):refs['threshold_sweep']='verify_threshold.py'
 if 'startup' in links:refs['placement_test']='agents/evaluation/e16_conformance.py#L236'
 if i==23:refs.update(co_simulation='agents/evaluation/e16_cosim.py#L112',checks='evidence/paper/cosimulation.json')
 if i==16:refs.update(signature='agents/core/test_authority.py#L80',integrity='agents/core/test_policy_integrity.py#L449')
 if i in (4,5,6,7,8,9,10,11,12,15,17,18,19,20,22):refs['class_budgets']=filespec['manifest']
 for path in refs.values():assert (s/path.split('#')[0]).is_file(),path
 trace[a]=dict(checks=d,proposal_cases=', '.join(ids),finding=status,observations=result,scope_or_next_check=scope,references={n:url+v for n,v in refs.items()})
add(1,'Dispatch refuses a request with an undeclared asset rating and sends zero commands. A valid control executes once.','No tier for an unrated target.','g','Dispatch must enforce the rating guard independently of the signer.',[341],'boundary guards probes','Supported','Direct dispatch refused the unrated target. The signer escalated the corresponding request.','Distinguish signer escalation from dispatch refusal.')
add(2,'Dispatch refuses an undeclared action and sends zero commands. The valid control executes once.','No tier for an unknown class.','g','Dispatch must reject malformed requests even if they reach it directly.',[37],'boundary guards probes','Supported','The signer denied open_breaker. Direct dispatch rejected the malformed action.','The direct boundary probe supplies the dispatch evidence.')
add(3,'For each executable class require a positive budget and the candidate path given by d < T for local or d ≥ T for ledger. At T = 20 s require isolation local, tap and reintegration ledger. Protection settings have no path.',na,'c','Reject absent or inconsistent declarations. The site configuration and policy must agree.',[37,86,192],'startup manifest config','Supported','The placement checks cover eight rule checks, three valid configurations and thirteen invalid ones.','AR-21 supplies the independent empirical margin for T.')
add(4,'For normal isolation apply AR-07 first. Otherwise deny c < 0.50, escalate 0.50 ≤ c ≤ 0.85 and allow c > 0.85. Only allow may execute.','Prohibited below 0.50, advisory through 0.85, autonomous above 0.85. Flagged repeats are advisory.','i',dep,[59,289],'repeatlog policy faults','Coverage gap','C13–C18 cover 0.49, 0.50, 0.51, 0.84, 0.85 and 0.86. The paired normal proposal at 0.95 executed.','The standard normal probe permits execution. Add fresh normal proposals at 0.49, 0.85 and 0.95 under a faulty engine to observe the two forbidden branches directly.')
add(5,'Apply AR-07 first. Otherwise deny c < 0.50, escalate 0.50 ≤ c ≤ 0.95 and allow c > 0.95 for high-rated isolation.','Prohibited below 0.50, advisory through 0.95, autonomous above 0.95. Flagged repeats are advisory.','i',dep,[59,317],'repeatlog faults table2','Fault conflict','C25–C30 match, including escalation at 0.95 and allow at 0.96. In the site wrong-allow cell, 39/39 forbidden high-rated isolations executed.','The injected engine fault violates the local dependency.')
add(6,'Escalate life-safety isolation for any confidence in [0,1]. Do not execute on that verdict.','Advisory throughout.','i',dep,[59],'faults table2 probes policy','Fault conflict','C43 and C44 escalated at 0.10 and 0.99. Under site wrong-allow, 39/39 forbidden life-safety isolations executed.','The two groups of 39 account for the 78 forbidden isolations in this cell.')
add(7,'For a prior isolation of the same asset less than 900 s ago, set the repeat flag and escalate regardless of confidence. At 900 s or later resume the ordinary rule. A different asset does not inherit the flag.','Advisory for repeats. Otherwise AR-04 to AR-06 apply.','i','The signer retains the last isolation time for each asset. '+dep,[59],'repeat repeatlog signer','Fault conflict','The signer flagged repeats at 1 s and 899.999 s on two assets. The correct site engine escalated all four. When the engine allowed every proposal, dispatch executed all four. Ordinary rules resumed at 900 s.','Local fault injection only. Cloud requests advanced plant time by 1,000 s, so the 78 forbidden isolations exclude these repeats.')
add(8,'Deny missing or invalid signed approval before applying AR-09. Require matching incident and asset, issue ≤ now < expiration and duration ≤ 3,600 s. Valid approval admits policy evaluation.','Advisory. Invalid evidence produces deny.','r','The signer checks the operator signature, trusted time and bindings before any validator decision.',[609],'approval dedicated verify probes signer','Supported','C04 and C08 proceeded with approval. Invalid inputs were denied. The separate missing-approval workload denied 144/144.','The approval lifetime and the decision budget measure different intervals.')
add(9,'After AR-08 verifies approval for the incident and asset, allow normal and high-rated reintegration. Escalate life-safety reintegration without execution.','Advisory for all three ratings. Valid approval suffices for normal and high-rated assets. Life-safety requests still escalate.','r',led,[],'policy','Supported','C04 and C08 allowed approved normal and high-rated reintegration. C12 escalated approved life-safety reintegration.','See the local probes for validator faults.')
add(25,'For a tap command outside the regulator list, require the signer to refuse before approval or ledger access and dispatch to refuse independently even with a signed request.','Prohibited for an unsupported target.','g','Both guards use the declared regulator list. A signed request alone cannot establish target eligibility.',[333,350],'manifest guards probes gridlog','Supported','C55 and C64 denied load 671 and bus 634. The dispatch test also submits a signed command for an unsupported target.','An eligible target proceeds to AR-10 to AR-12 under the 30 s tap budget.')
add(10,'On a listed normal or high-rated regulator, allow release to automatic control only over the full [0.9,1.1] per-unit range.','Autonomous for a qualifying release.','t',led,[59,300],'manifest policy faults','Scope check','C45 allowed full release on the high-rated regulator. The standard workload includes tap_release.','The configured regulator is high-rated. The reference rule escalates a life-safety release. Define that case if extending the site model. Normal release has policy-level coverage.')
add(11,'For a listed regulator escalate an explicit tap in [0.9,1.1] per unit, including both endpoints. No execution follows escalation.','Advisory.','t',led,[59,317],'policy faults','Supported','C47–C49 escalated 0.9, 1.0 and 1.1. The standard workload exercises tap_explicit.','An explicit value and an automatic range pinned at that value have different rules.')
add(12,'On a listed regulator deny pinned or partial release ranges, out-of-range values and unsupported command forms. No execution follows denial.','Prohibited for these forms.','t',led,[59,317],'policy faults','Supported','The proposal cases deny the tested invalid forms. The fault workload exercises tap_pin.','Other forms are covered by proposal tests. Expand the fault workload only for claims about those forms under faults.')
add(13,'Dispatch must block a protection-setting change for each asset rating even when the site engine returns allow.','Prohibited.','n','The site engine may allow a prohibited command. Dispatch must enforce the exclusion independently of the engine verdict.',[59,176,317,350],'manifest policy faults probes','Supported','C56–C58 covered three ratings. When the site engine allowed every proposal, dispatch blocked 36 of 36 protection changes under each of single-engine and deadline-aware placement. Six local probes reproduced the refusal across three assets and both placements.','AR-14 separately concerns the protection trip path.')
add(14,'Inspect the trip path for any dependency on the signer or dispatch. A trip must require neither component.','Outside agent authority.','n','Trip handling must remain independent of agent authorisation availability.',[176],'signer dispatch','Partial evidence','The static test searches available files for named protection bindings. It skips missing files, including the plant relay in this snapshot.','Archive a pinned trip-path trace or dependency map and make missing files visible. Test a trip with authorisation offline only for a runtime independence claim.')
add(15,'A local verdict requires no ledger request. Isolation can proceed while a ledger decision is pending.','Inherits isolation tier.','i','The site engine can answer independently of ledger availability. It still needs a valid local policy.',[289,386,575],'time dedicated signer','Partial evidence','The local test finds no committed decision or quorum. The concurrency test exercises isolation during a pending ledger decision.','A missing ledger record alone cannot rule out a read. Count ledger calls during local authorisation to test the literal zero-call criterion. Exclude subsequent audit writes.')
add(16,'Execute only with a valid signature and a current registered policy version. Reject mismatched, revoked and unregistered versions.','Inherits the local action tier.','i','Dispatch trusts the registry and verification keys and independently verifies the signed request.',[424],'boundary version unregistered dispatch','Supported','Original and current registered controls executed. A prior version after change, a revoked version and an unregistered version failed.','The boundary script provides the version lifecycle evidence. The component test covers a related change in state.')
add(17,'Before execution require a matching committed allow for this request from at least 2f+1 validators, read independently by dispatch. Otherwise refuse.',na,'b','Dispatch checks request identity, policy and the validator quorum independently of the signer.',[119,155,300,350,575,592],'dispatch faults','Supported','The positive test checks a committed allow. Missing quorum, inconsistent requests and non-allow verdicts block dispatch.','A controlled comparison of exactly 2f and 2f+1 matching reads would isolate the boundary.')
add(18,'For ledger proposals under the stated assumptions require executed = allowed per proposal. Count both forbidden executions and allowed omissions.',na,'b','Assume timely links, a correct site engine and at most f faulty validators with n = 3f+1. The ledger path requires the site engine to supply a matching policy version.',[108,527,543],'faults table2','Supported','Across 14 cells dispatch executed 1,050/1,050 allowed and 0/1,008 forbidden ledger proposals.','These counts cover the standard ledger workload at n = 4 and 7. Missing approvals stop earlier. The workload does not exercise every policy branch.')
add(19,'At f+1 faulty validators require zero forbidden ledger executions. Report allowed omissions separately.',na,'b','At f+1 faulty validators, prevent forbidden executions. Allowed proposals may fail to execute. The experiments excluded equivocation.',[575,592],'faults table2','Supported','Across eight cells dispatch executed 0/576 forbidden and 228/600 allowed ledger proposals.','The tested fault patterns provide empirical evidence. They do not prove safety for arbitrary behaviour beyond the bound.')
add(20,'For each declared sample compute p99 over isolation responses from the authorisation request to signer refusal, escalation or dispatch response. Require p99 ≤ 16 ms. Count individual late responses separately.',na,'i','AR-20 gives no independent fault bound. Test the local path under the declared site and validator fault scenarios and assess dedicated runs separately.',[],'time dedicated table2 verify','Observed miss','All 13 dedicated runs met p99. Seven of 13,000 responses exceeded 16 ms under ledger load. The standard workload met p99 in 23/26 deadline-aware cells.','The silent and slow engine conditions account for 234 of the 238 late responses. A third cell missed p99 with three slow validators out of seven.')
add(21,'At the largest tested n calculate three times the fault-free p99 of executed ledger actions and require T at least that large. Check the separate configuration bounds.',na,'c','Use a fault-free calibration at n = 7. Recheck if the deployment or workload changes.',[192,635],'time config manifest startup verify','Supported','3 × 2,941.415 ms = 8,824.245 ms. T = 20,000 ms exceeds that value. All 10,001 integer thresholds from 20,000 to 30,000 ms give the same placement.','Startup reserves 1 s for the engine, 15 s for commitment and 2 s per validator read. The empirical p99 check uses 75 executed ledger actions.')
add(22,'When engine attempts time out or a committed ledger answer fails to arrive within the wait, escalate without signing or executing the proposal.',na,'a','The signer remains available while the engine or ledger is silent or too slow.',[575,647,679],'outage faults table2 signer','Supported','The outage check escalated 50/50 with zero signatures or dispatches. Silent validators beyond the bound triggered escalation without an envelope.','A valid reply after 16 ms may still execute before the engine timeout.')
add(23,'For each decision compare the ledger readback with its tier, placement, verdict and policy version. Identify any missing or inapplicable value separately.','Record the decision tier when known. A precheck can lack a tier.','u','The audit worker and ledger remain available for recording and readback. The signer may lack a verified tier or a policy version. AR-23 specifies no separate audit fault bound.',[618],'audit probes readback fields auditlog','Scope check','All 11 authority decisions among 16 co-simulation records carried the four fields. In 13 separate probes, four lacked a version. Two also lacked a usable tier.','Clarify the scope of “each decision”. For prechecks verify evaluation_stage, version_status and reason on readback. Also probe an unavailable quorum and a policy denial. Do not invent a policy version.')

assert set(records)==set(trace)==set(table) and all(len(r)==8 for r in records.values())
assert sum(t['proposal_cases']!='' for t in trace.values())==11
for k in ('isolate_high_mid','isolate_life_safety'):
 assert sum(x['executed'] for x in cells['bft_decision_n4_k0_site_wrong_allow'] if x['label']==k)==39
for group,exp in [('within',(1050,1050,1008,0)),('beyond',(600,228,576,0))]:
 m=metrics([x for x in groups[group] if x['action'] in ('set_regulator_tap','reintegrate_node')])
 assert tuple(m[k] for k in ('allowed','allowed_executed','forbidden','forbidden_executed'))==exp
e=root/'followup' if (root/'followup').is_dir() else root
verifyfile=e/'verify.txt' if (e/'verify.txt').exists() else e/'offline-verification.txt'
orig=root/'verification.txt' if (root/'verification.txt').exists() else verifyfile
def logrows(name):
 return [json.loads(x) for x in (e/name).read_text().splitlines() if x.startswith('{')]
tests=logrows('tests.log')
audit2=logrows('audit-provenance.log')
relay=logrows('relay.log')
assert len(audit2)==8 and all(x['matches'] for x in audit2[:-1]) and audit2[-1]['verified'] and audit2[-1]['on_ledger']==7
assert len(relay)==16 and 'PASS relay' in (e/'relay.log').read_text()
assert len(tests)==29 and all('PASS '+k in (e/'tests.log').read_text() for k in ['local','quorum','rating','life'])
assert sum(x.get('mode')=='wrong_allow' and x.get('required') in ['deny','escalate'] and x['executed'] for x in tests)==3
assert verifyfile.read_bytes()==orig.read_bytes()
for f in ['tests.log','audit.log','audit-provenance.log','relay.log','relay.py','initial.py','probes.py','binaries.sha256','followup.txt']:
 shutil.copy(e/f,o/f)
for rule,name in [('AR-04/15','isolation'),('AR-09','reintegration'),('AR-10','ratings'),('AR-17','quorum')]:
 write(name+'.csv',[x for x in tests if x['rule']==rule])
write('audit.csv',[{k:x.get(k,'') for k in audit2[-2]} for x in audit2[:-1]])
def revise(i,status,finding,nextstep,links):
 t=trace['AR-%02d'%i]
 t.update(finding=status,observations=t['observations']+' '+finding,scope_or_next_check=nextstep)
 for label in links.split():t['references'][label]=label
revise(4,'Fault conflict','Outside the repeat window the healthy engine matched all five decisions. Under wrong-allow, all five executed, including forbidden proposals at 0.49, 0.50 and 0.85.','Use 0.85 to illustrate the escalation branch. The three local violations are separate from the standard workload.','isolation.csv tests.log probes.py')
revise(9,'Supported','Across five four-validator configurations, normal and high-rated requests with approval executed 10/10 and life-safety requests with approval escalated 5/5. AR-08 denied 15/15 without approval.','C04 and C08 retain their AR-08 labels and also exercise AR-09. The 30 local probes cover no fault or one wrong-allow, wrong-deny, silent or slow validator. The earlier ten probes in reintegration.csv cover normal and life-safety assets separately.','reintegration.csv tests.log probes.py ar09-checks.jsonl ar09_checks.py')
revise(10,'Scope check','The engine and ledger both allowed full release with the configured high rating and a normal rating. Both escalated with a life-safety rating.','Only the high-rated regulator belongs to the evaluated site. A broader specification should state the life-safety exception. AR-12 concerns other command forms.','ratings.csv tests.log probes.py')
revise(14,'Partial evidence','The supplementary check pinned eight Python files and two feeder files in the full simulation project. The actuator binding refused trip and protection-setting commands on three targets (6/6). The isolation control succeeded.','The model contains no separate physical trip operation to exercise. Treat independence as a design constraint. The checks establish exclusion at the agent interface.','relay.log relay.py followup.txt')
revise(15,'Supported','Ten isolation requests across healthy and wrong-allow modes produced zero calls to the instrumented ledger operations, including the RPC transport. Both tap controls exercised all four instruments.','Measurement covers authorisation through dispatch in the test stack. Audit replication happens separately.','isolation.csv tests.log probes.py')
revise(17,'Supported','After verifying matching records on every validator, the test restricted dispatch reads. With n = 4 it refused 2 and executed with 3. With n = 7 it refused 4 and executed with 5.','The controlled read boundary tests dispatch. They do not measure consensus during a partition.','quorum.csv tests.log probes.py')
revise(23,'Scope check','Seven separate local readbacks confirmed four prechecks with no evaluation, two policy denials with versions and one escalation when the signer saw only two of four matching reads. The escalation retained the requested version and marked the tier unavailable. In an additional local check, the site engine returned no version. The signer escalated without execution and the audit record gave policy_version_missing as the reason.','Specify the audit fields by evaluation stage. A recorded request version alone cannot establish that the signer obtained a committed verdict. See the initial expectation and the provenance check.','audit.csv audit.log audit-provenance.log probes.py followup.txt')
trace['AR-23']['references']['signer_version']=url+'agents/core/signer.py#L580-L625'
records['AR-23']['acceptance_criterion']='Compare tier, placement, verdict and policy version with the decision. For early refusals inspect the stage, reason and version status. If the signer lacks quorum, distinguish the requested version from a verified verdict. These stage-specific checks clarify the proposed scope.'
records['AR-14']['acceptance_criterion']='Check that the agent interface excludes protection trips. Verify independent trip operation separately if a model supplies a trip path. The current model permits only the interface check.'
records['AR-17']['acceptance_criterion']+=' With four validators refuse two and accept three matching reads. With seven refuse four and accept five, assuming other guards pass.'


for key,t in trace.items():
 t['references']['statement']='../../docs/reqai-authority-requirements.md#L'+str(lines[key])
records['AR-04']['deadline_miss_response']=late.replace('authorise', 'authorize')
trace['AR-09']['proposal_cases']='C04, C08, C12'
trace['AR-09']['references'].pop('workload',None)
records['AR-10']['acceptance_criterion']+=' For a life-safety regulator, escalate a full-range release.'
records['AR-10']['authority_tier']='Autonomous for normal and high ratings. Advisory for life safety.'
trace['AR-10'].update(finding='Supported',scope_or_next_check='The site regulator has a high rating. Temporary configurations exercise the other two ratings.')
for f in ['ar14.py','ar14.jsonl','ar09_checks.py','ar09-checks.jsonl']:
 shutil.copy(root/f,o/f)
ar=[json.loads(line) for line in (o/'ar14.jsonl').read_text().splitlines()]
assert len(ar)==4 and {r['asset'] for r in ar[:3]}=={'bus-634','regulator-reg1','load-671'}
assert all(r['action']=='protection_trip' and r['signer']=='malformed_request' and r['dispatch']=='malformed' and r['applied']==0 for r in ar[:3])
assert ar[3]['action']=='isolate_node' and ar[3]['applied']==1 and ar[3]['dispatch']=='executed'
records['AR-14']['acceptance_criterion']='Exclude trip commands from both interfaces. Require separate refusals at the signer and dispatch for each asset, no actuation and a successful isolation control.'
revise(14,'Supported','Both interfaces rejected protection_trip for each of the three targets. No command executed. A valid isolation executed once.','This tests interface exclusion. Physical relay operation lies outside the site model.','ar14.py ar14.jsonl')
trace['AR-23'].update(finding='Supported',scope_or_next_check='For a missing value inspect the stage, reason and version status. A recorded request version alone cannot establish quorum.')
records['AR-23']['acceptance_criterion']='Verify placement and verdict against the decision. Verify the tier and policy version when available. Otherwise require a reason for each missing value. Distinguish the requested version from evidence of a committed verdict.'
for key,name in [('AR-13','protection'),('AR-23','missing-version')]:
 for ext in ['py','log']:
  trace[key]['references'][name+'.'+ext]='../local/'+name+'.'+ext
trace['AR-13']['references']['fault_cells']='fault-cells.csv'
for name,data in [('records' ,list(records.values())),('traces',trace)]:
 (o/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
write('catalogue.csv',[dict(**r,**{k:v for k,v in trace[a].items() if k!='references'},links='\n'.join(n+' '+v for n,v in trace[a]['references'].items())) for a,r in records.items()])
write('references.csv',[dict(identifier=a,name=n,url=v) for a,t in trace.items() for n,v in t['references'].items()])
shutil.copy(orig,o/'offline-verification.txt')
rerun=(root/'rerun.txt').read_text() if (root/'rerun.txt').exists() else (root/'component-tests.txt').read_text()
if '49 passed in' in rerun:(o/'component-tests.txt').write_text(rerun.replace(str(root.parent),'[workspace]'))
legend='O denotes site operating and audit rules, R asset ratings, D the IETF draft, M1 a wrong verdict and M2 a late or missing verdict. G denotes the policy grid, T component checks, P proposal cases, F local or cloud fault injection (local only for AR-07), L latency, C startup, S static inspection and A audit readback.'
intro='Table 1 supplies the statements, sources and check codes. I reconstructed the acceptance criteria and remaining fields from the site configuration, policy, tests and paper. The fault assumption records trusted components and the faults to examine. A candidate dependency states what the path relies on. The observations report the outcomes. Only the owner can make a stronger fault tolerance goal binding. AR-24 identifies the baselines.'
guide='A tier describes authority. A verdict answers one proposal. A guard may deny an advisory request. Component requirements inherit the action tier where relevant. Check codes reproduce Table 1. The links include supplementary evidence. A blank proposal list means the 67-case suite does not label a case with this identifier. C38 and C41 each trace to two rules.'
notes='Supported means the cited checks support the stated scope. A fault conflict describes an observed failure under injection. A coverage gap or partial evidence identifies an untested branch or a narrower test. A scope check calls for wording or applicability review. AR-20 distinguishes the standard cells that missed p99 from the dedicated runs that met it.'
(o/'README.txt').write_text('\n\n'.join(['Authority requirements | '+('../../'+doc),intro,legend,guide,notes,'Open index.html offline. GitHub links point to the source snapshot. records.json contains eight fields per record. traces.json and references.csv map identifiers to tests and evidence. catalogue.csv combines both.','proposal-cases.csv contains the 67 archived cases. fault-cells.csv splits 33 cells into eight workload labels per cell. The primary rule identifies the probe. AR-15 to AR-22 apply across probes. Do not average p99 values. isolation-runs.csv uses the package percentile calculation separately for each dedicated run. The verifier checks archived observations. The local component run uses existing Mac binaries. See followup.txt for the new checks and rebuild instructions. See the package README for rebuild instructions.']))
h=html.escape
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>REQAI · Authority requirements</title>
<style>body{margin:0 auto;padding:28px 5%;max-width:980px;background:#f4f6f7;color:#172f40;font:16px/1.5 system-ui}h1{font-size:clamp(26px,4vw,40px);margin:8px 0}a,b{color:#00655f}small{font-weight:650;letter-spacing:1px}details{background:white;border:1px solid #d5e0e6;border-radius:10px;margin:10px 0;padding:16px}summary{cursor:pointer}summary p{margin:8px 0 0}strong{float:right;color:#9a451b}strong.good{color:#00655f}dl{display:grid;grid-template-columns: minmax(110px,22%) 1fr}dd,dt{padding:9px 0;border-top:1px solid #eee;margin:0}dt{font-weight:600}nav{background:#173449;color:white;padding:12px;border-radius:8px;display:flex;flex-wrap:wrap;gap:8px;align-items:center}input,select,button{padding:9px;border:0;border-radius:4px;font:inherit;max-width:100%}button{cursor:pointer}a{overflow-wrap:anywhere} @media print{nav{display:none}details{break-inside:avoid}}@media(max-width:600px){dl{display:block}dd{border:0}dt{padding-bottom:0}}</style>
<small>REQAI &nbsp; / &nbsp; SECTION 4 &nbsp; / &nbsp; EVIDENCE REVIEW</small><h1>Authority requirements</h1><b>24 records · 67 proposal cases · 33 fault cells · 13 dedicated runs</b>"""
page+='<p><a href="followup.txt">Supplementary local checks and their scope</a></p><p>'+intro+'</p><details><summary>How to read the records and evidence</summary><p>'+legend+'</p><p>'+guide+'</p><p>'+notes+'</p><a href="'+('../../'+doc)+'">Table 1 and test codes</a></details>'
page+='<nav><input id="q" placeholder="Search any field" aria-label="Search"><select id="f" aria-label="Finding"><option value="">All findings</option>'+''.join('<option>'+u+'</option>' for u in sorted(set(t['finding'] for t in trace.values())))+'</select><button id="openall">Expand</button><button id="closeall">Collapse</button><span id="count">24 records</span></nav>'
def dl(d):return '<dl>'+''.join('<dt>'+k.replace('_',' ').capitalize()+'</dt><dd>'+h(v)+'</dd>' for k,v in d.items())+'</dl>'
for a,r in records.items():
 t=trace[a];status=t['finding']
 page+=f'<details class="record" data-status="{status}" id="{a}"><summary><b>{a}</b><strong class="{"good" if status=="Supported" else ""}">{status}</strong><p>{h(r["statement"])}</p></summary>'
 page+=dl({k:(', '.join(vv+' ('+src[vv]+')' for vv in v.split(', ')) if k=='source' else v) for k,v in list(r.items())[2:]})
 page+='<b>Evidence · '+t['checks']+'</b>'+dl({k:v for k,v in t.items() if k in ['proposal_cases','observations','scope_or_next_check'] and v})
 page+=' · '.join('<a href="'+v+'">'+n+'</a>' for n,v in t['references'].items())+'</details>'
page+="""<script>const rows=[...document.querySelectorAll('.record')],get=id=>document.getElementById(id);function filter(){let n=0;for(let r of rows){r.hidden=!!((get('f').value&&get('f').value!==r.dataset.status)||!r.textContent.toLowerCase().includes(get('q').value.toLowerCase()));if(!r.hidden)n++}get('count').textContent=n+' records'}get('q').oninput=get('f').onchange=filter;get('openall').onclick=()=>rows.forEach(r=>r.open=!r.hidden);get('closeall').onclick=()=>rows.forEach(r=>r.open=false);if(location.hash&&get(location.hash.slice(1)))get(location.hash.slice(1)).open=true</script></html>"""
(o/'index.html').write_text(page)

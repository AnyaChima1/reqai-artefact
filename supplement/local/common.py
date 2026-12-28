from agents.core.test_reqai import _site,REG,RELEASE
from agents.core.manifest import load_manifest,set_active_manifest
from agents.core import decisions,ledger,reqai
from unittest.mock import patch
import json,time
set_active_manifest(load_manifest('reqai-substation'))
def emit(**kw): print(json.dumps(kw),flush=True)
def apply(s,r):
 return s.dispatch(r['envelope'],r['signature']) if r.get('envelope') else {}

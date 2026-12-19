#!/usr/bin/env python3
"""Offline factual completeness checker; NOT a legal compliance determination."""
import json,sys
from pathlib import Path
path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'legal-compliance/intake/client_data_inventory.json'
obj=json.loads(path.read_text())
missing=[]
for section,keys in {'client':['legal_name','website','contact_email','operating_jurisdictions','customer_jurisdictions','target_age','industry'],'product':['site_type','accounts','subscriptions','ai_features'],'user_rights_process':['contact','identity_verification','export_method','deletion_method']}.items():
 for key in keys:
  if obj.get(section,{}).get(key) in ('',None,[]):missing.append(f'{section}.{key}')
if not obj.get('data_inventory'):missing.append('data_inventory')
else:
 for i,d in enumerate(obj['data_inventory']):
  for k in ('category','source','purpose','retention','deletion_method'):
   if not d.get(k):missing.append(f'data_inventory[{i}].{k}')
if not obj.get('legal_review',{}).get('approved'):missing.append('legal_review.approved')
print('Intake completeness:', 'INCOMPLETE' if missing else 'ALL REQUIRED FIELDS POPULATED')
for p in missing:print('-',p)
print('This check does not assess substantive legal compliance.')
sys.exit(1 if missing else 0)

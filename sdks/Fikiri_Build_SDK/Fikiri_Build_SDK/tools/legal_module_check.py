#!/usr/bin/env python3
"""Offline structural completeness checker; NOT legal compliance or legal advice."""
import json,sys
from pathlib import Path
if len(sys.argv)!=2:
 print('Usage: python tools/legal_module_check.py path/to/client_policy_profile.json');sys.exit(2)
p=Path(sys.argv[1]); x=json.loads(p.read_text()); f=x.get('features') or {}
req=['entity_name','contact_email','domain','jurisdictions_served','audience_age','data_categories','processors','retention_rules','rights_contact_process','service_description','evidence']
missing=[k for k in req if not x.get(k) or x.get(k)=='unknown']
mod={'accounts':'accounts-and-user-content','payments':'payments-subscriptions','subscriptions':'payments-subscriptions','analytics_cookies':'analytics-cookies-marketing','marketing':'analytics-cookies-marketing','ai_chat':'ai-chatbots-automation','children':'children-education','health_sensitive':'health-sensitive','financial_sensitive':'financial-credit-tax','media_location':'media-photos-location','ecommerce':'ecommerce-marketplace','eu_uk':'jurisdiction-eu-uk'}
selected=sorted({v for k,v in mod.items() if f.get(k) is True})
print('Selected optional modules: '+(', '.join(selected) or '(none; baseline only)'))
print('Missing/unknown fields: '+(', '.join(missing) or '(none in structural checklist)'))
print('Client approval: '+str(x.get('client_approved') is True));print('Legal review recorded: '+str(x.get('legal_reviewed') is True))
if missing or not x.get('client_approved'):sys.exit(1)
print('Intake STRUCTURALLY COMPLETE ONLY. Check legal applicability, accuracy and legal review independently.')

"""Offline SDK utility contracts and active policy reachability; not client E2E."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def tool(name,*args):
    return subprocess.run([sys.executable,str(ROOT/'tools'/name),*map(str,args)],capture_output=True,text=True,timeout=10)

class UtilityContracts(unittest.TestCase):
    def test_scan_independent_fixture(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); (p/'src/pages').mkdir(parents=True); (p/'src/pages/index.jsx').write_text('')
            (p/'package.json').write_text('{"dependencies":{"react":"1","stripe":"1"}}')
            (p/'.env').write_text('SYNTHETIC_SECRET=never_export')
            (p/'node_modules').mkdir(); (p/'node_modules'/'student.txt').write_text('')
            before={x.relative_to(p):x.read_bytes() for x in p.rglob('*') if x.is_file()}
            r=tool('repo_module_audit.py',p); self.assertEqual(r.returncode,0,r.stderr)
            report=json.loads(r.stdout); self.assertEqual(report['files_examined'],2)
            ids={x['id'] for x in report['candidate_modules']}
            self.assertEqual(ids,{'frontend','legal-payments','integrations'})
            self.assertTrue(all(x['confidence']=='candidate-only' for x in report['candidate_modules']))
            self.assertNotIn('never_export',r.stdout); self.assertNotIn('.env',r.stdout)
            self.assertEqual(before,{x.relative_to(p):x.read_bytes() for x in p.rglob('*') if x.is_file()})
    def test_scan_limit_and_invalid_root(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); (p/'a.txt').write_text(''); (p/'b.txt').write_text('')
            r=tool('repo_module_audit.py',p,'--max-files','1'); self.assertEqual(r.returncode,0,r.stderr)
            data=json.loads(r.stdout); self.assertEqual(data['files_examined'],1); self.assertTrue(data['scan_incomplete'])
            self.assertEqual(tool('repo_module_audit.py',p/'missing').returncode,2)
    def test_default_intake_blocks(self):
        r=tool('check_intake.py'); self.assertEqual(r.returncode,1)
        self.assertIn('client.legal_name',r.stdout); self.assertIn('legal_review.approved',r.stdout)
        self.assertIn('does not assess substantive legal compliance',r.stdout)
    def test_intake_structural_positive_and_negative(self):
        data={'client':{k:'example' for k in ['legal_name','website','contact_email','operating_jurisdictions','customer_jurisdictions','target_age','industry']},'product':{'site_type':'example','accounts':False,'subscriptions':False,'ai_features':False},'user_rights_process':{k:'example' for k in ['contact','identity_verification','export_method','deletion_method']},'data_inventory':[{k:'example' for k in ['category','source','purpose','retention','deletion_method']}],'legal_review':{'approved':True}}
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'data.json';p.write_text(json.dumps(data)); r=tool('check_intake.py',p)
            self.assertEqual(r.returncode,0); self.assertIn('ALL REQUIRED FIELDS POPULATED',r.stdout)
            data['data_inventory'][0]['retention']=''; p.write_text(json.dumps(data));r=tool('check_intake.py',p)
            self.assertEqual(r.returncode,1);self.assertIn('data_inventory[0].retention',r.stdout)
    def test_legal_module_routing_and_approval(self):
        data={k:'synthetic' for k in ['entity_name','contact_email','domain','jurisdictions_served','audience_age','data_categories','processors','retention_rules','rights_contact_process','service_description','evidence']}
        data.update(features={'payments':True,'subscriptions':True,'ai_chat':True,'children':False},client_approved=True,legal_reviewed=False)
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'profile.json';p.write_text(json.dumps(data));r=tool('legal_module_check.py',p)
            self.assertEqual(r.returncode,0); self.assertIn('Selected optional modules: ai-chatbots-automation, payments-subscriptions',r.stdout)
            self.assertIn('Legal review recorded: False',r.stdout);self.assertIn('STRUCTURALLY COMPLETE ONLY',r.stdout)
            data['client_approved']=False;p.write_text(json.dumps(data));self.assertEqual(tool('legal_module_check.py',p).returncode,1)
            self.assertEqual(tool('legal_module_check.py').returncode,2)

class ActivePolicyContracts(unittest.TestCase):
    def test_manifest_and_policy_route(self):
        m=json.loads((ROOT/'fikiri-sdk.json').read_text()); self.assertEqual(m['version'],(ROOT/'VERSION').read_text().strip())
        for mod in m['modules'].values():
            for key in ('entry','router','manifest','frontend_gate','release_gate'):
                if key in mod:self.assertTrue((ROOT/mod[key]).is_file(),mod[key])
        self.assertEqual(m['modules']['engineering_validation']['entry'],'quality/ENGINEERING_VALIDATION_STANDARD.md')
        for path in ('START_HERE.md','standards/CORE_RULES.md','standards/MODULE_ROUTER.md','prompts/AGENT_BUILD_DIRECTIVE.md','checklists/END_TO_END_RELEASE_GATE.md','quality/ENGINEERING_VALIDATION_STANDARD.md'):
            self.assertIn('quality/FIKIRI_TESTING_STANDARD.md',(ROOT/path).read_text(),path)
        for path in ('quality/WEBSITE_READINESS_GATE.md','adoption/ADOPTION_POLICY.md','quality/PRODUCTION_ENGINEERING_AMENDMENTS.md','quality/SECURITY_CONTROL_MAP.md','quality/REQUIREMENT_TEST_MATRIX.csv'):
            self.assertTrue((ROOT/path).is_file(),path)

#!/usr/bin/env python3
"""Read-only SDK module candidate scan. Filename/manifests evidence only; no network or secret reads."""
import argparse,json,re,sys
from pathlib import Path
VERSION='0.5.0'
SKIP={'.git','node_modules','.next','.venv','venv','dist','build','coverage','vendor','.cache','__pycache__','uploads','storage','media','data','logs','tmp','.turbo'}
SAFE_MANIFESTS={'package.json','requirements.txt','pyproject.toml','Pipfile','Cargo.toml','go.mod','composer.json','Gemfile','pom.xml','build.gradle','docker-compose.yml','compose.yml'}
RULES={
 'frontend':(['package.json','vite.config','next.config','src/pages','src/app','app/page','pages/index','index.html'],['react','next','vite','vue','svelte','tailwind']),
 'backend':(['api/','backend/','server/','routes/','main.py','app.py','manage.py'],['fastapi','express','django','flask','nestjs','sqlalchemy']),
 'accounts-access':(['auth/','middleware/','login','signup','clerk'],['clerk','auth0','next-auth','passport','firebase-auth']),
 'integrations':(['webhook','integrations/','worker','queue','jobs/'],['bullmq','celery','redis','stripe','twilio']),
 'media':(['upload','images/','storage/','media/'],['boto3','sharp','cloudinary','pillow']),
 'ecommerce':(['cart','checkout','products/','shop/'],['woocommerce','medusa','saleor','shopify']),
 'legal-baseline':(['privacy','terms','contact','form','lead','intake'],[]),
 'legal-accounts':(['login','signup','auth/','user/'],['clerk','auth0','next-auth']),
 'legal-payments':(['checkout','subscription','billing','payment'],['stripe','paypal','paddle']),
 'legal-analytics':(['analytics','cookie','consent','tracking'],['gtag','google-analytics','posthog','mixpanel']),
 'legal-ai':(['chatbot','assistant','llm','rag'],['openai','anthropic','langchain']),
 'legal-children':(['student','parent','guardian','tutor'],[]),
 'legal-media-location':(['upload','photo','location','geo'],[]),
}
MAP={'frontend':['playbooks/FRONTEND_DESIGN.md','quality/FRONTEND_GATE.md'], 'backend':['playbooks/BACKEND_ARCHITECTURE.md'], 'accounts-access':['quality/ACCESS_GATE.md'],'integrations':['quality/INTEGRATION_GATE.md','knowledge/INCIDENTS.md'],'media':['quality/MEDIA_GATE.md'],'ecommerce':['catalog/commerce.md'],'legal-baseline':['legal-compliance/modules/BASELINE_PRIVACY.md','legal-compliance/modules/BASELINE_TERMS.md'], 'legal-accounts':['legal-compliance/modules/ACCOUNTS_AND_USER_CONTENT.md'], 'legal-payments':['legal-compliance/modules/PAYMENTS_SUBSCRIPTIONS.md'],'legal-analytics':['legal-compliance/modules/ANALYTICS_COOKIES_MARKETING.md'],'legal-ai':['legal-compliance/modules/AI_CHATBOTS_AUTOMATION.md'],'legal-children':['legal-compliance/modules/CHILDREN_EDUCATION.md'],'legal-media-location':['legal-compliance/modules/MEDIA_PHOTOS_LOCATION.md']}

def scan(repo,max_files=6000):
 repo=repo.resolve()
 if not repo.is_dir(): raise ValueError('Repository root must exist and be a directory')
 paths=[];manifest=[];incomplete=False
 for p in repo.rglob('*'):
  if len(paths)>=max_files: incomplete=True;break
  if any(part in SKIP or part.startswith('.env') for part in p.relative_to(repo).parts):continue
  if p.is_symlink() or not p.is_file(): continue
  rel=p.relative_to(repo).as_posix()
  if len(rel)>250:continue
  paths.append(rel)
  if p.name in SAFE_MANIFESTS and p.stat().st_size<=100_000 and len(manifest)<30:
   try:
    s=p.read_text(errors='replace').lower()
    # never expose file body; just presence of a dependency name
    manifest.append((rel,s))
   except OSError:incomplete=True
 pathlow=[p.lower() for p in paths]
 out=[]
 for module,(pathkeys,depkeys) in RULES.items():
  evidence=[]
  for key in pathkeys:
   matches=[p for p,low in zip(paths,pathlow) if key in low]
   evidence += [{'kind':'path','path':p,'match':key} for p in matches[:3]]
  for dep in depkeys:
   for name,content in manifest:
    if re.search(r'(?<![\w-])'+re.escape(dep)+r'(?![\w-])',content): evidence.append({'kind':'manifest-indicator','path':name,'match':dep});break
  if evidence:out.append({'id':module,'confidence':'candidate-only','evidence':evidence[:8],'references':MAP.get(module,[]),'decision':'requires owner approval'})
 return {'schema_version':'1.0','scanner_version':VERSION,'repository':str(repo),'files_examined':len(paths),'scan_incomplete':incomplete,'candidate_modules':out,'mandatory_note':'No changes were made. File paths and dependencies are weak signals, not proof of deployed features, data collection or legal applicability. Inspect manually; seek approval before editing.'}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('repo');ap.add_argument('--output');ap.add_argument('--max-files',type=int,default=6000);a=ap.parse_args()
 try:r=scan(Path(a.repo),a.max_files)
 except (ValueError,OSError) as e:print(str(e),file=sys.stderr);return 2
 data=json.dumps(r,indent=2)
 if a.output:Path(a.output).write_text(data+'\n')
 else:print(data)
 return 0
if __name__=='__main__':sys.exit(main())

"""Targeted mutations on disposable source copies, never on release tree."""
import tempfile, shutil, subprocess, sys, json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
mutations=[
 ('manifest binding','if encode(actual)!=encode(expected):','if False:'),
 ('report signature verification','return verify(Envelope(record[\'payload\'].encode(\'ascii\'),bytes.fromhex(record[\'signature\'])),public,domain)','return json_load(record[\'payload\'].encode(\'ascii\'))'),
 ('report context binding','if (r.get(\'manifest_sha256\')','if False and (r.get(\'manifest_sha256\')'),
 ('approval restriction','if r.get(\'production_approved\') is not False','if False and r.get(\'production_approved\') is not False'),
 ('filesystem permissions','or s.st_mode & 0o077:','or False:'),
 ('provenance identity',"producer=e['signer']","producer='unknown'"),
]
rows=[]
for name,old,new in mutations:
    with tempfile.TemporaryDirectory() as d:
        p=Path(d); shutil.copytree(root/'security_sdk',p/'security_sdk'); shutil.copytree(root/'tests',p/'tests')
        f=p/'security_sdk/assurance.py'; text=f.read_text(); assert text.count(old)==1; f.write_text(text.replace(old,new))
        proc=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p','test_assurance.py','-v'],cwd=p,capture_output=True,text=True,timeout=30)
        rows.append(dict(mutation=name,detected=proc.returncode!=0,output=proc.stdout+proc.stderr))
print(json.dumps(rows,indent=2))
assert all(r['detected'] for r in rows)

import argparse,json
from pathlib import Path
from .resolver import resolve

def main():
    p=argparse.ArgumentParser(description='Read-only capability planning; no automatic adoption or deployment')
    p.add_argument('command',choices=['resolve','scan','audit','plan'])
    p.add_argument('path',type=Path);args=p.parse_args()
    if args.command=='scan':
        # Inventory only; do not read credentials, execute project code or follow symlinks.
        paths=[str(x.relative_to(args.path)) for x in args.path.rglob('*') if x.is_file() and not x.is_symlink() and x.name in ('pyproject.toml','package.json','wmill.yaml','automation.json')]
        result={'inventory':sorted(paths),'behavior':'NOT TESTED'}
    else:
        obj=json.loads(args.path.read_text()); workflows=obj['workflows']
        result={k:resolve(v) for k,v in workflows.items()}
        if args.command!='resolve': result={'selection':result,'evidence':'NOT TESTED','production_approved':False,'note':'Manual evidence review required; no files modified'}
    print(json.dumps(result,indent=2))
if __name__=='__main__': main()

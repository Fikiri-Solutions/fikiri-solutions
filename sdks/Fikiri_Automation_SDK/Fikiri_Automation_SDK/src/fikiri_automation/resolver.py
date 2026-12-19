from .registry import REGISTRY
FLAGS={'critical','external_write','scheduled','sensitive','ai_required','ai_approved','human_approval'}
def resolve(spec):
    if not isinstance(spec,dict) or set(spec)-FLAGS or any(v is not None and type(v) is not bool for v in spec.values()): raise ValueError('invalid workflow flags')
    results={}
    for name,rule in REGISTRY.items():
        vals=[spec.get(x) for x in rule.get('any',rule.get('all',[]))]
        if not rule: state='required'
        elif 'any' in rule: state='required' if True in vals else 'conditional' if None in vals else 'not_applicable'
        else: state='not_applicable' if False in vals else 'conditional' if None in vals else 'required'
        results[name]=state
    if spec.get('ai_required') is True and spec.get('ai_approved') is not True: results['ai']='blocked' if spec.get('ai_approved') is False else 'conditional'
    return results

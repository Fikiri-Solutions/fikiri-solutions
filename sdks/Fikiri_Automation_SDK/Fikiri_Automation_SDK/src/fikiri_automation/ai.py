"""Optional restricted classification interface; no provider calls or tool privileges."""
from dataclasses import dataclass

@dataclass(frozen=True)
class AIPolicy:
    approved_providers: tuple[str,...]=()
    max_chars: int=4000

def classify(text, provider_name, classifier, policy):
    if provider_name not in policy.approved_providers: raise PermissionError('provider not approved')
    if not isinstance(text,str) or len(text)>policy.max_chars: raise ValueError('input limit')
    result=classifier(text) # supplied synthetic or separately approved callable
    if not isinstance(result,dict) or set(result)!={'category'} or result['category'] not in ('lead','appointment','review'):
        return {'category':'review'}
    return result

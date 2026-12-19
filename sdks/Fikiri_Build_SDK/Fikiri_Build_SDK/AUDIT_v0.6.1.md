# v0.6.1 adoption-safety update

v0.6.1 adds explicit rules for introducing newer Fikiri SDK versions into repositories that already have working applications or locally customized SDK files.

## Added
- `adoption/ADOPTION_POLICY.md`

## Core behavior
Agents must:
- inspect before replacing
- preserve complete and functional implementations
- adopt SDK controls by intent rather than exact code shape
- select only relevant modules
- mark irrelevant controls N/A
- preserve stronger repo-specific rules
- merge locally modified SDK files instead of overwriting them
- keep SDK adoption separate from application remediation
- avoid architecture/provider/framework changes solely for SDK consistency
- report application changes before making them

## Routed into
- `prompts/AGENT_BUILD_DIRECTIVE.md`
- `standards/CORE_RULES.md`
- `START_HERE.md`
- `SDK_MODULE_PICKER.md`
- `fikiri-sdk.json`

This update is specifically designed to prevent an agent from breaking down a fully functional repo simply to make it resemble the canonical SDK.

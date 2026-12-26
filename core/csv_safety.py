"""CSV export safety for spreadsheet consumers."""

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def csv_safe_cell(value):
    """Prefix text that Excel or Sheets would run as a formula (CSV injection).

    Lead fields come from public forms, so a name like ``=HYPERLINK(...)`` must
    export as text. Non-string values (ids, scores) are returned unchanged.
    """
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value

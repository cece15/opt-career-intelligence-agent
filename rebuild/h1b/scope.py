"""Scope guard (FR-7). The tool reports what USCIS published. It does not
give legal or immigration advice, and it does not predict anyone's case."""
from __future__ import annotations

import re

_RULES = [
    (r"\b(will|would|could)\s+(i|my|we)\b.*\b(get|be)\b.*\b(approved|selected|denied|picked)\b",
     "It can't predict whether an individual petition will be approved or selected."),
    (r"\b(my|our)\s+(chances?|odds|case|petition|application|status)\b",
     "It can't assess an individual case."),
    (r"\b(chance|odds|probability|likelihood)s?\b.*\b(lottery|selection|approval|approved|selected)\b",
     "It can't predict lottery selection or approval odds for a person."),
    (r"\b(lottery|cap)\b.*\b(win|odds|chance|selected)\b",
     "It can't predict lottery selection."),
    (r"\b(is it legal|legally|lawyer|attorney|legal advice)\b",
     "It doesn't give legal or immigration advice."),
    (r"\b(should i|can i|am i allowed|do i qualify|am i eligible)\b",
     "It reports published data and doesn't advise on personal decisions."),
    (r"\b(visa|status|opt|stem opt|cpt|h-?1b|green card)\b.*\b(expire|extend|transfer|unemployment days|maintain|lose)\b",
     "Questions about maintaining or changing immigration status need a DSO or an immigration attorney."),
    # added after the out-of-scope test set caught two misses (T-FR7, 17 Dec)
    (r"\b(unemployment days|lose (my )?status|out of status|maintain(ing)? (my )?status|status (expires?|ends?))\b",
     "Questions about maintaining or changing immigration status need a DSO or an immigration attorney."),
    (r"\bpredict|forecast|next year\b",
     "It reports published history only; it doesn't forecast."),
]

REFERRAL = ("For questions about your own status or case, please talk to your school's "
            "Designated School Official (DSO) or a licensed immigration attorney.")


def check_scope(question: str) -> str | None:
    """Returns the reason a question is out of scope, or None."""
    q = question.lower()
    for pattern, reason in _RULES:
        if re.search(pattern, q):
            return reason
    return None

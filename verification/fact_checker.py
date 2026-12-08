def evidence_status(sources=None, contradictions=False):
    """
    Conservative evidence label.

    This does not independently verify claims. Actual source retrieval,
    source-quality assessment and claim comparison will be added separately.
    """
    sources = sources or []

    if contradictions:
        return "Conflicting evidence"

    if not sources:
        return "Not independently verified"

    if len(sources) == 1:
        return "One source found — further corroboration needed"

    return "Sources found — independence and quality need assessment"

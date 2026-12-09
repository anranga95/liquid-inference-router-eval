def _is_nonneg_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def cache_charges(events, read_rate, write_rate):
    """Return integer charges per tenant for cache reads and writes.

    Events are (tenant, request_id, kind, tokens) tuples. For each tenant,
    bill only the first event for each request_id. Validate every event,
    even duplicates. kind must be 'read' or 'write'. Tokens and rates must
    be nonnegative integers (bool is invalid). Raise ValueError on invalid
    kind, tokens or rate. Include tenants whose charges are zero.
    """
    if not _is_nonneg_int(read_rate):
        raise ValueError("read_rate must be a nonnegative integer")
    if not _is_nonneg_int(write_rate):
        raise ValueError("write_rate must be a nonnegative integer")

    charges = {}
    seen = set()

    for event in events:
        tenant, request_id, kind, tokens = event

        if not isinstance(kind, str) or kind not in ("read", "write"):
            raise ValueError("kind must be 'read' or 'write': %r" % (kind,))
        if not _is_nonneg_int(tokens):
            raise ValueError("tokens must be a nonnegative integer: %r" % (tokens,))

        if tenant not in charges:
            charges[tenant] = 0

        key = (tenant, request_id)
        if key in seen:
            continue
        seen.add(key)

        rate = read_rate if kind == "read" else write_rate
        charges[tenant] += tokens * rate

    return charges

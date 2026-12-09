def cache_charges(events, read_rate, write_rate):
    """Return integer charges per tenant for cache reads and writes.

    Events are (tenant, request_id, kind, tokens) tuples. For each tenant,
    bill only the first event for each request_id. Validate every event,
    even duplicates. kind must be 'read' or 'write'. Tokens and rates must
    be nonnegative integers (bool is invalid). Raise ValueError on invalid
    kind, tokens or rate. Include tenants whose charges are zero.
    """
    for rate in (read_rate, write_rate):
        if isinstance(rate, bool) or not isinstance(rate, int) or rate < 0:
            raise ValueError("rates must be nonnegative integers")

    charges = {}
    seen = set()

    for tenant, request_id, kind, tokens in events:
        if kind not in ("read", "write"):
            raise ValueError("kind must be 'read' or 'write'")
        if (
            isinstance(tokens, bool)
            or not isinstance(tokens, int)
            or tokens < 0
        ):
            raise ValueError("tokens must be a nonnegative integer")

        charges.setdefault(tenant, 0)
        key = (tenant, request_id)
        if key in seen:
            continue
        seen.add(key)

        rate = read_rate if kind == "read" else write_rate
        charges[tenant] += tokens * rate

    return charges

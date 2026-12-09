def cache_charges(events, read_rate, write_rate):
    """Return integer charges per tenant for cache reads and writes.

    Events are (tenant, request_id, kind, tokens) tuples. For each tenant,
    bill only the first event for each request_id. Validate every event,
    even duplicates. kind must be 'read' or 'write'. Tokens and rates must
    be nonnegative integers (bool is invalid). Raise ValueError on invalid
    kind, tokens or rate. Include tenants whose charges are zero.
    """

    def _check_nonnegative_int(value, name):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(
                "%s must be a nonnegative integer, got %r" % (name, value)
            )

    _check_nonnegative_int(read_rate, "read_rate")
    _check_nonnegative_int(write_rate, "write_rate")

    charges = {}
    seen = set()

    for tenant, request_id, kind, tokens in events:
        if kind not in ("read", "write"):
            raise ValueError("kind must be 'read' or 'write', got %r" % (kind,))

        _check_nonnegative_int(tokens, "tokens")

        key = (tenant, request_id)
        if key in seen:
            continue
        seen.add(key)

        rate = read_rate if kind == "read" else write_rate
        charges[tenant] = charges.get(tenant, 0) + tokens * rate

    return charges

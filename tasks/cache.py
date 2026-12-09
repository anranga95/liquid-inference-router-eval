def cache_charges(events, read_rate, write_rate):
    """Return integer charges per tenant for cache reads and writes.

    Events are (tenant, request_id, kind, tokens) tuples. For each tenant,
    bill only the first event for each request_id. Validate every event,
    even duplicates. kind must be 'read' or 'write'. Tokens and rates must
    be nonnegative integers (bool is invalid). Raise ValueError on invalid
    kind, tokens or rate. Include tenants whose charges are zero.
    """
    raise NotImplementedError

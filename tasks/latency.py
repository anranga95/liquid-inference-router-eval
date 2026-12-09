def fastest_offer(offers, cap):
    """Select the name of the fastest eligible offer, or None.

    Each (name, cost, samples) tuple has a unique name, a nonnegative integer
    cost, and a sequence of nonnegative integer output speeds. Skip offers
    above cap. Offers with at least five samples rank ahead of unmeasured
    offers, even if their median is zero. Rank measured offers by descending
    median (average the middle two for even lengths), then ascending cost,
    then ascending name. Rank unmeasured offers by ascending cost and name.
    All comparisons must be exact for arbitrary-size Python integers.
    """
    raise NotImplementedError

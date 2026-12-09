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
    best_key = None
    best_name = None

    for name, cost, samples in offers:
        if cap is not None and cost > cap:
            continue

        data = sorted(samples)
        n = len(data)

        if n >= 5:
            # Use twice the median to keep everything in exact integers.
            mid = n // 2
            if n % 2:
                doubled_median = 2 * data[mid]
            else:
                doubled_median = data[mid - 1] + data[mid]
            key = (0, -doubled_median, cost, name)
        else:
            key = (1, 0, cost, name)

        if best_key is None or key < best_key:
            best_key = key
            best_name = name

    return best_name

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
    measured = []
    unmeasured = []

    for name, cost, samples in offers:
        if cost > cap:
            continue

        speeds = sorted(samples)
        count = len(speeds)
        if count >= 5:
            middle = count // 2
            if count % 2:
                twice_median = 2 * speeds[middle]
            else:
                twice_median = speeds[middle - 1] + speeds[middle]
            measured.append((-twice_median, cost, name))
        else:
            unmeasured.append((cost, name))

    if measured:
        return min(measured)[2]
    if unmeasured:
        return min(unmeasured)[1]
    return None

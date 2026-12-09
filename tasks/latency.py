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
        n = len(speeds)

        if n >= 5:
            # Twice the median, kept as an exact integer: for odd lengths,
            # 2 * middle; for even lengths, the sum of the two middle values.
            # Comparing doubled medians is equivalent to comparing medians,
            # and avoids any floating-point rounding for huge integers.
            if n % 2 == 1:
                double_median = 2 * speeds[n // 2]
            else:
                double_median = speeds[n // 2 - 1] + speeds[n // 2]
            measured.append((-double_median, cost, name))
        else:
            unmeasured.append((cost, name))

    if measured:
        measured.sort()
        return measured[0][2]

    if unmeasured:
        unmeasured.sort()
        return unmeasured[0][1]

    return None

import hashlib, random, json
SEED_TEXT = "cost-of-a-correct-result/next-block-task-draw/2026-12-10"
seed = int(hashlib.sha256(SEED_TEXT.encode()).hexdigest()[:16], 16)
eligible = sorted([
 "astropy/astropy#20969", "astropy/astropy#21004", "astropy/astropy#21006", "astropy/astropy#21053",
 "pydata/xarray#11947", "pydata/xarray#11983",
 "pytest-dev/pytest#15439", "pytest-dev/pytest#15486", "pytest-dev/pytest#15571",
])
order = eligible[:]; random.Random(seed).shuffle(order)
print(json.dumps({"seed_text": SEED_TEXT, "seed": seed, "eligible_sorted": eligible, "draw_order": order}, indent=1))

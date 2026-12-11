# Grader for pydata/xarray PR 11947 (issue 11946). Native platform, pinned base image (same as pytest 15439).
# Test dependencies: xarray's dev pytest plugins (its pytest config needs them) plus scipy, cftime and dask[array]; not the full [complete] extra.
FROM python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN apt-get update -q && apt-get install -y -q --no-install-recommends git ca-certificates build-essential && rm -rf /var/lib/apt/lists/*
RUN git clone -q --filter=blob:none https://github.com/pydata/xarray.git /testbed && cd /testbed && git checkout -q dd55260aabf1f5ee14bd34de0e88a04a50b3e64e
WORKDIR /testbed
RUN pip install -q --no-cache-dir -e . scipy cftime 'dask[array]' hypothesis pytest pytest-env pytest-mypy-plugins pytest-timeout pytest-xdist pytest-asyncio && pip freeze > /pip-freeze.txt

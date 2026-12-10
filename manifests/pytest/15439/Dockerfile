# Grader for pytest-dev/pytest PR 15439 (issue 15436). Native platform, pinned base image.
FROM python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN apt-get update -q && apt-get install -y -q --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
RUN git clone -q https://github.com/pytest-dev/pytest.git /testbed && cd /testbed && git checkout -q 27fd96a202cd17bbe97acca47cb3dfa10787875f
WORKDIR /testbed
RUN pip install -q --no-cache-dir -e '.[dev]' && pip freeze > /pip-freeze.txt

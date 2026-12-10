# Grader for pytest-dev/pytest PR 15571 (issue 15570). Native platform, pinned base image.
FROM python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN apt-get update -q && apt-get install -y -q --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
RUN git clone -q https://github.com/pytest-dev/pytest.git /testbed && cd /testbed && git checkout -q fbd7387aa9d5b49352e62a881d524e4624ce4db0
WORKDIR /testbed
RUN pip install -q --no-cache-dir -e '.[dev]' && pip freeze > /pip-freeze.txt

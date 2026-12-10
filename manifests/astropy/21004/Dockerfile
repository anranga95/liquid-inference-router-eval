# Grader for astropy/astropy PR 21004 (issue 20789). Native platform, pinned base image (same as pytest 15439).
FROM python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN apt-get update -q && apt-get install -y -q --no-install-recommends git ca-certificates build-essential && rm -rf /var/lib/apt/lists/*
RUN git clone -q --filter=blob:none https://github.com/astropy/astropy.git /testbed && cd /testbed && git checkout -q 9a89cad2ebe0e0d7eb9657bb8aa4279fe6b15c5a
WORKDIR /testbed
RUN pip install -q --no-cache-dir -e '.[test]' && pip freeze > /pip-freeze.txt

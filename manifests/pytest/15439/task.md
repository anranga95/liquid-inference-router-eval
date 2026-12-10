# pytest-dev__pytest-15439

Indirectly promoted fixture keeps a finalized parent after #15224
## Reproduction

A function-scoped fixture can be promoted to module scope using indirect parametrization. If its parametrized parent changes while the child's parameter stays the same, the child must be finalized before the old parent and set up against the new one. After #15224, the next test receives the previous parent's closed resource.

Save this as test_scope.py and run `python -m pytest -q test_scope.py` with plugin autoload disabled. No third-party plugins are required.

```python
import pytest


@pytest.fixture(scope="module", params=["first", "second"])
def parent(request):
    resource = {"name": request.param, "open": True}
    yield resource
    resource["open"] = False


@pytest.fixture
def child(parent):
    yield parent
    assert parent["open"]


@pytest.mark.parametrize("child", [None], indirect=True, scope="module")
def test_current_parent(child, parent):
    assert child is parent
    assert child["open"]
```

## Observed results

- Released pytest 9.2.0 passes both cases.
- On merge commit `2c69f05ca0e4df3516a843c81002a506757f803d`, the first case passes. For the second case the child has `{"name": "first", "open": False}` while the parent has `{"name": "second", "open": True}`. The identity assertion fails, and the child's teardown subsequently fails its open-resource assertion.
- A corresponding class-scoped indirect parametrization also reproduced the regression. The merge's first parent passes both the class and module reproductions.

The new registration guard in `FixtureDef.execute` checks the declared fixture scope. With this indirect parameter the effective request scope is module. In a local control, skipping the parent registration only when *both* scopes were function preserved the optimization for ordinary function fixtures and passed both scope-override cases.

## Environment

Windows 11, CPython 3.12.3. Fresh environments with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`. Both contained colorama 0.4.6, iniconfig 2.3.1, packaging 26.3, pluggy 1.7.0, and Pygments 2.21.0. The pytest versions were 9.2.0 from PyPI and 10.0.0.dev51+g2c69f05ca built from the pinned upstream commit.

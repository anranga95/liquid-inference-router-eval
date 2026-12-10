# pytest-dev__pytest-15571

Assertion explanation crashes or says "identical items" when comparing two dataclass classes
- [x] a detailed description of the bug or problem you are having
- [x] output of `pip list` from the virtual environment you are using
- [x] pytest and operating system versions
- [x] minimal example if possible

Comparing two dataclass (or attrs) *classes* with `==` gives a wrong explanation under the failed assert:

```python
from dataclasses import dataclass

@dataclass
class A:
    x: int

@dataclass
class B:
    x: int

@dataclass
class C:
    x: int = 1

@dataclass
class D:
    x: int = 1

def test_no_default():
    assert A == B

def test_with_default():
    assert C == D
```

Output:

```
E       AssertionError: assert <class 'test_dccls.A'> == <class 'test_dccls.B'>
E         
E         (pytest_assertion plugin: representation of details failed: .../site-packages/_pytest/assertion/_compare_any.py:111: AttributeError: type object 'A' has no attribute 'x'.
E          Probably an object has a faulty __repr__.)

E       AssertionError: assert <class 'test_dccls.C'> == <class 'test_dccls.D'>
E         
E         Omitting 1 identical items, use -vv to show
```

`assert C == int` also gives the AttributeError note, attrs classes behave the same, and so does a dataclass instance whose field holds such a class (`Holder(kind=A) == Holder(kind=B)`, inside the drill-down).

The branch in `_compare_eq_any` checks `type(left) is type(right)` and `isdatacls(left) or isattrs(left)`. For two classes both types are `type`, and `dataclasses.is_dataclass` and the `__attrs_attrs__` check are also true for the class itself, so `_compare_eq_cls` reads field values off the class objects.

`pip list`:

```
Package   Version
--------- -------
attrs     26.1.0
iniconfig 2.3.1
packaging 26.4
pip       26.3
pluggy    1.7.0
Pygments  2.21.0
pytest    9.2.0
```

Versions: pytest 9.2.0 (same code on main, 26a3e48), Python 3.14.7, macOS 27.2.1.

AI tool used: Claude Code (Claude Opus 5.5).

Reviewed and tested by me before submitting. AI-assisted.

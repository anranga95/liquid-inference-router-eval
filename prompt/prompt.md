You are fixing a bug in the Python library more-itertools. Produce a patch.

## Bug report (behavior only)

`numeric_range` equality (`==`) and hashing (`hash()`) raise `OverflowError` when the range contains more than `sys.maxsize` values, although constructing such a range and testing its truth value work. The built-in `range` supports both operations on the same arguments.

```python
from more_itertools import numeric_range

numeric_range(10**30) == numeric_range(10**30)
# OverflowError: cannot fit 'int' into an index-sized integer
hash(numeric_range(10**30))
# OverflowError: cannot fit 'int' into an index-sized integer

range(10**30) == range(10**30)  # True
hash(range(10**30))             # succeeds
```

Expected behavior: for integer arguments of any size, `numeric_range` equality and hashing should behave like the built-in `range` on the same arguments (equal sequences compare equal and hash equal, unequal ones compare unequal, and such ranges work as dictionary keys). Do not change any other observable behavior of `numeric_range`, including what other operations and built-in functions currently return or raise.

## Relevant source

File: `more_itertools/more.py`, lines 2276-2513 (the complete `numeric_range` class, unchanged from the repository). The module already imports `Sequence`, `count`, `partial`, `takewhile`, `gt`, `lt` and the other names used here.

```python
class numeric_range(Sequence):
    """An extension of the built-in ``range()`` function whose arguments can
    be any orderable numeric type.

    With only *stop* specified, *start* defaults to ``0`` and *step*
    defaults to ``1``. The output items will match the type of *stop*:

        >>> list(numeric_range(3.5))
        [0.0, 1.0, 2.0, 3.0]

    With only *start* and *stop* specified, *step* defaults to ``1``, typed
    to match *stop* - *start*. The output items will match the type of
    ``start + step``:

        >>> from decimal import Decimal
        >>> start = Decimal('2.1')
        >>> stop = Decimal('5.1')
        >>> list(numeric_range(start, stop))
        [Decimal('2.1'), Decimal('3.1'), Decimal('4.1')]

    With *start*, *stop*, and *step*  specified the output items will match
    the type of ``start + step``:

        >>> from fractions import Fraction
        >>> start = Fraction(1, 2)  # Start at 1/2
        >>> stop = Fraction(5, 2)  # End at 5/2
        >>> step = Fraction(1, 2)  # Count by 1/2
        >>> list(numeric_range(start, stop, step))
        [Fraction(1, 2), Fraction(1, 1), Fraction(3, 2), Fraction(2, 1)]

    If *step* is zero, ``ValueError`` is raised. Negative steps are supported:

        >>> list(numeric_range(3, -1, -1.0))
        [3.0, 2.0, 1.0, 0.0]

    Be aware of the limitations of floating-point numbers; the representation
    of the yielded numbers may be surprising.

    ``datetime.datetime`` objects can be used for *start* and *stop*, if *step*
    is a ``datetime.timedelta`` object:

        >>> import datetime
        >>> start = datetime.datetime(2019, 1, 1)
        >>> stop = datetime.datetime(2019, 1, 3)
        >>> step = datetime.timedelta(days=1)
        >>> items = iter(numeric_range(start, stop, step))
        >>> next(items)
        datetime.datetime(2019, 1, 1, 0, 0)
        >>> next(items)
        datetime.datetime(2019, 1, 2, 0, 0)

    """

    _EMPTY_HASH = hash(range(0, 0))

    def __init__(self, *args):
        argc = len(args)
        if argc == 1:
            (self._stop,) = args
            self._start = type(self._stop)(0)
            self._step = type(self._stop - self._start)(1)
        elif argc == 2:
            self._start, self._stop = args
            self._step = type(self._stop - self._start)(1)
        elif argc == 3:
            self._start, self._stop, self._step = args
        elif argc == 0:
            raise TypeError(
                f'numeric_range expected at least 1 argument, got {argc}'
            )
        else:
            raise TypeError(
                f'numeric_range expected at most 3 arguments, got {argc}'
            )

        self._zero = type(self._step)(0)
        if self._step == self._zero:
            raise ValueError('numeric_range() arg 3 must not be zero')
        self._growing = self._step > self._zero

    def __bool__(self):
        if self._growing:
            return self._start < self._stop
        else:
            return self._start > self._stop

    def __contains__(self, elem):
        try:
            self.index(elem)
        except ValueError:
            return False
        return True

    def __eq__(self, other):
        # numeric_range object equality is intended to mirror the built-in range
        # object's equality.
        # https://github.com/python/cpython/blob/f5c4880151b609e0a0a0b05c292d36b18038c061/Objects/rangeobject.c#L499
        if not isinstance(other, numeric_range):
            return False

        if self is other:
            return True

        len_self = len(self)
        if len_self != len(other):
            return False

        if not len_self:
            return True

        if self._start != other._start:
            return False

        if len_self == 1:
            return True

        return self._step == other._step

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._get_by_index(key)
        elif isinstance(key, slice):
            start_idx, stop_idx, step_idx = key.indices(self._len)
            return numeric_range(
                self._start + start_idx * self._step,
                self._start + stop_idx * self._step,
                self._step * step_idx,
            )
        else:
            raise TypeError(
                'numeric range indices must be '
                f'integers or slices, not {type(key).__name__}'
            )

    def __hash__(self):
        # numeric_range hashing is intended to mirror the built-in range object's
        # hashing.
        # https://github.com/python/cpython/blob/f5c4880151b609e0a0a0b05c292d36b18038c061/Objects/rangeobject.c#L570
        len_self = len(self)
        if not len_self:
            return hash((len_self, None, None))
        if len_self == 1:
            return hash((len_self, self._start, None))
        return hash((len_self, self._start, self._step))

    def __iter__(self):
        values = (self._start + (n * self._step) for n in count())
        if self._growing:
            return takewhile(partial(gt, self._stop), values)
        else:
            return takewhile(partial(lt, self._stop), values)

    def __len__(self):
        return self._len

    @cached_property
    def _len(self):
        if self._growing:
            start = self._start
            stop = self._stop
            step = self._step
        else:
            start = self._stop
            stop = self._start
            step = -self._step
        distance = stop - start
        if distance <= self._zero:
            return 0
        else:  # distance > 0 and step > 0: regular euclidean division
            q, r = divmod(distance, step)
            n = int(q) + int(r != self._zero)
            # The division above measures the distance to cover, but the items
            # are produced by repeated multiplication (see `__iter__`). With
            # inexact arithmetic the two disagree at the boundary, so settle
            # the count against the items themselves.
            while n and not self._before_stop(n - 1):
                n -= 1
            while self._before_stop(n):
                n += 1
            return n

    def _before_stop(self, i):
        value = self._start + i * self._step
        return value < self._stop if self._growing else value > self._stop

    def __reduce__(self):
        return numeric_range, (self._start, self._stop, self._step)

    def __repr__(self):
        if self._step == 1:
            return f"numeric_range({self._start!r}, {self._stop!r})"
        return (
            f"numeric_range({self._start!r}, {self._stop!r}, {self._step!r})"
        )

    def __reversed__(self):
        start = self._start
        step = self._step
        for i in reversed(range(self._len)):
            yield start + i * step

    def count(self, value):
        return int(value in self)

    def index(self, value):
        if self._growing:
            if self._start <= value < self._stop:
                q, _ = divmod(value - self._start, self._step)
                return self._index_near(int(q), value)
        else:
            if self._start >= value > self._stop:
                q, _ = divmod(self._start - value, -self._step)
                return self._index_near(int(q), value)

        raise ValueError(f"{value} is not in numeric range")

    def _index_near(self, i, value):
        # `i` is the quotient of the division of `value` by the step, which
        # locates the value on the grid of items this range produces. For
        # exact types that quotient is the index. For inexact ones (floats)
        # it can land one short, and the remainder of the division is not a
        # reliable membership test either: `numeric_range(0.0, 1.0, 0.1)`
        # yields 0.30000000000000004, which leaves a non-zero remainder.
        # So compare against the item the range actually produces there.
        for candidate in (i, i + 1):
            if 0 <= candidate < self._len:
                if self._start + candidate * self._step == value:
                    return candidate

        raise ValueError(f"{value} is not in numeric range")

    def _get_by_index(self, i):
        if i < 0:
            i += self._len
        if i < 0 or i >= self._len:
            raise IndexError("numeric range object index out of range")
        return self._start + i * self._step

```

## Output format

Reply with exactly one unified diff in a single fenced code block tagged `diff`. Use the paths `a/more_itertools/more.py` and `b/more_itertools/more.py`, with at least three lines of unchanged context around each hunk, matching the source above exactly. Modify only `more_itertools/more.py`; do not add or change tests. You may write a short explanation before the code block. Nothing after it will be read.

# ReactiveComponent

> **Diátaxis:** reference · **Canonical:** `docs/reference/REACTIVE.md` · **Layer:** ux-dom  
> Map: [INDEX.md](../INDEX.md).

Server-side component that keeps its **fields** and no content: every paint calls `render()` with the
fields as they are then.

## Natural API (preferred)

```python
from dataclasses import dataclass
from ux_dom import ReactiveComponent
from ux_dom.dom import div, button

@dataclass(eq=False)
class Counter(ReactiveComponent):
    count: int = 0

    def render(self, count=0):
        return div(f"Count: {count}", id="c")

    def increment(self):
        self.count += 1

c = Counter(count=0)
c.increment()
assert "1" in str(c)
```

## Rules

1. Declare the state as **dataclass fields**, and mirror them as **`render` parameters** (same names).
   `render()` gets the values themselves, not copies.
2. Change the fields. The next paint (`str()`, `__render__`, a stream) shows them.
3. **Children and attributes from outside are refused** with a `TypeError`: `add()`, `+=`, a `with`
   block, `component["class"] = …`. The next paint would be without them. Make children a field that
   `render()` puts into its tags. For attributes write the component into a `Fragment` with these
   attributes, or make them a field.
4. **A value that can be read only once is refused** (a generator, an iterator, an open file): the
   second paint would be empty. Make it a tuple or a list.
5. `render()` builds its tags anew. It may return a tag that you keep; but a tag that you keep and
   put into a `Fragment` with attributes *inside* `render()` gets them again at every paint.
6. One instance is one state. Whoever paints it next sees its last values, so make one per visitor.

## When something fails

If `render()` raises, or the `x-data` of a group cannot be merged with it, the paint raises, and the
next one raises again until the fields are right. Fields are not set back. Nothing else needs repair,
because nothing was kept.

A missing argument of `render()` also raises at the paint, not when the component is made.

## Reading it

`get()`, `in` and `matches()` call `render()` first, so they see the fields as they are now. `children`
and `component["id"]` show the last paint; before the first one there is nothing. A change to a tag
that you got this way is not in the next paint.

## In a group

The attributes of a `Fragment` or `DataSet` around the component are given to its tags at each paint,
by the rules for a tag. In another group it gets the attributes of that one only.

Field values go through normal escaping: the component does not make HTML from a visitor safe.

Tests: `tests/01_core/test_reactive_component.py`, `tests/01_core/test_reactive_old_content.py`,
`tests/01_core/test_reactive_stress_chaos.py`. See also [COMPONENTS.md](COMPONENTS.md).

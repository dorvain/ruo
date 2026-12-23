# ruo-test

Headless backend and backend conformance kit for Ruo.

Use `render` to mount an element, query nodes and fire events:

```python
from ruo import Text
from ruo_test import render

result = render(Text(children=["Hello"]))
result.getByText("Hello")
```

Every `ruo.HostConfig` backend can be checked against the shared contract with
the conformance kit:

```python
from ruo_test import CONFORMANCE_CASES, runConformance

runConformance(backend)
# or parameterize your own test suite over CONFORMANCE_CASES
```

Part of [Ruo](https://github.com/ruolab/ruo). MIT licensed.

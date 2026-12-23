# ruo-toga

Toga backend and desktop app runner for Ruo, the cross-platform UI framework
for Python.

Install the backend with its extra:

```bash
pip install "ruo-toga[toga]"
```

Run an element tree in a native window:

```python
from ruo import Text, View
from ruo_toga import RuoApp

app = RuoApp(View(children=[Text(children=["Hello"])]), title="Hello")
app.run()
```

For file-based router apps, use the CLI from the app directory:

```bash
ruo run
```

Part of [Ruo](https://github.com/ruolab/ruo). MIT licensed.

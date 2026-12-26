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

`ruo run` reads `ruoconfig.py` (or `[tool.ruo]` in `pyproject.toml`) and passes
the configured `title`, `size`, `theme` and `styles` to `RuoApp`, which
forwards the theme and stylesheet to the root for `className` resolution.

Part of [Ruo](https://github.com/ruolab/ruo). MIT licensed.

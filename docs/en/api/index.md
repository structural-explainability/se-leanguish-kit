# API Reference

From the kit root, read both puzzles from the included fixture.

```python
from pathlib import Path

from se_leanguish_kit.jigsaw import export

bundle = export(Path("tests/jigsaw"))
for reading in bundle["readings"]:
    print(reading["english"])
```

::: se_leanguish_kit.jigsaw

::: se_leanguish_kit.readings

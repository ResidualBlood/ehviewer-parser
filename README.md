# ehviewer-parser

Pure Python library for parsing Ehviewer `.ehviewer` SpiderInfo metadata files and directory utilities.

## Features

- Parse Ehviewer SpiderInfo `VERSION1` and `VERSION2` files without external dependencies.
  Both versions have seven header lines after the version marker (a file without a marker is read as `VERSION1`, with the header starting on the first line); `VERSION1` still carries the sixth one (`previewPerPage`), but its value is ignored and `preview_per_page` is `None`.
- Fault-tolerant parsing with structured warnings for malformed or incomplete entries.
- Utility functions for gallery directory handling:
  - `strip_gid_prefix`: Strip leading GID prefixes from gallery names/folders.
  - `natural_key`: Natural sort key for filenames with numeric sequences.

## Installation

```bash
pip install ehviewer-parser
```

Or for local development:

```bash
pip install -e .
```

## Quick Start

```python
from ehviewer_parser import parse_spider_info, strip_gid_prefix, natural_key

text = """VERSION2
0
123456
abcdef123456
0
1
20
2
0 abcdef0001
1 abcdef0002
"""

info = parse_spider_info(text)
print(f"GID: {info.gid}, Token: {info.token}, Pages: {info.pages}")
print(f"P-Tokens: {info.p_tokens}")

clean_name = strip_gid_prefix("123456 - My Gallery Title", gid=123456)
print(clean_name)  # "My Gallery Title"
```

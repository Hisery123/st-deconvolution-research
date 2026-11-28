# Original CTW-RF historical ZIP archive (byte-exact split)

This directory stores the **original** 11,912,765-byte historical conference-paper ZIP as five consecutive binary parts. The GitHub connector rejected the 16 MB base64 payload of the single ZIP, so the archive was split **without compression, re-encoding, or modification**.

- Original filename: `SU0032_Final_Verification_Bonnie_original.zip`
- Original size: **11,912,765 bytes**
- SHA-256: `70b02a87311f1e6f208d97b59c4b2b5635107ff3046d85c82933728f3512262c`
- Order: `part01` through `part05` (2,500,000 bytes each except the last 1,912,765 bytes)

**For thesis writing, use the extracted PDF, TeX, bibliography and figures one directory above.** No reconstruction is needed for those files. The ZIP is retained for provenance.

To recover the exact original ZIP from downloaded parts using Python (run in the directory containing the parts):

```python
from pathlib import Path
import hashlib
stem = 'SU0032_Final_Verification_Bonnie_original.zip'
parts = [Path(stem + '.part' + f'{i:02d}') for i in range(1, 6)]
data = b''.join(p.read_bytes() for p in parts)
assert len(data) == 11912765
assert hashlib.sha256(data).hexdigest() == '70b02a87311f1e6f208d97b59c4b2b5635107ff3046d85c82933728f3512262c'
Path(stem).write_bytes(data)
```

This is a **historical manuscript**, not a substitute for November 2026 held-out and CARR results. Do not reuse outdated performance figures as if they were the new tests.

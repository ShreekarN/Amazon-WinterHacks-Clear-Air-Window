from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
example = ROOT / "frontend" / ".env.example"
target = ROOT / "frontend" / ".env.local"
api = os.environ.get("VITE_API_BASE_URL", "http://localhost:8000")
text = example.read_text(encoding="utf-8")
lines = []
for line in text.splitlines():
    if line.startswith("VITE_API_BASE_URL="):
        lines.append(f"VITE_API_BASE_URL={api.rstrip('/')}")
    else:
        lines.append(line)
target.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Wrote {target}")

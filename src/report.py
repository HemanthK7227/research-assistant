"""Helpers for saving a generated report to disk."""
import os
import re
from datetime import datetime, timezone


def save_report(title: str, markdown_report: str, out_dir: str = "reports") -> str:
    os.makedirs(out_dir, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    path = os.path.join(out_dir, f"{timestamp}-{slug}.md")
    with open(path, "w") as f:
        f.write(f"# {title}\n\n{markdown_report}\n")
    return path

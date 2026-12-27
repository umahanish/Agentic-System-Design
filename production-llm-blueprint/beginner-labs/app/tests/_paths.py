"""Put coding-agent/ and model/ on the import path, as when you run the code from those folders."""
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
for folder in (APP / "coding-agent", APP / "model", APP):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

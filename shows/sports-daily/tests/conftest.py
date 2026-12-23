"""The shows' engine, where install.sh puts it."""
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[3] / ".vdlc-engine"
if not (ENGINE / "vdlc_shows").is_dir():
    raise RuntimeError("the shows' engine isn't here yet: bash shows/sports-daily/install.sh pip install")
sys.path.insert(0, str(ENGINE))

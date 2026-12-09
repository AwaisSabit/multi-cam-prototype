"""Start the multi-cam studio: prints the join address and QR code, serves HTTPS."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from multicam.run import main

if __name__ == "__main__":
    main()

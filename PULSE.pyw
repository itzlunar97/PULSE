"""Double-click launcher: runs PULSE without a console window (.pyw files open with pythonw)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import hwmonitor  # noqa: E402

hwmonitor.App().root.mainloop()

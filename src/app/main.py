"""Entry point for COCO Dataset Merger desktop app."""

import sys
from pathlib import Path

# Ensure src is on path when running as module
src_root = Path(__file__).resolve().parent.parent
if str(src_root) not in sys.path:
    sys.path.insert(0, str(src_root))


def main() -> None:
    """Bootstrap the PySide6 application."""
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt

    from ui.wizard import MergeWizard

    app = QApplication(sys.argv)
    app.setApplicationName("COCO Dataset Merger")

    wizard = MergeWizard()
    wizard.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

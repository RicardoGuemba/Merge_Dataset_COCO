"""Main wizard - 5 pages for COCO dataset merge flow."""

from PySide6.QtWidgets import QWizard

from ui.tela_selecao import TelaSelecao
from ui.tela_premerge import TelaPremerge
from ui.tela_config import TelaConfig
from ui.tela_merge import TelaMerge
from ui.tela_export import TelaExport


class MergeWizard(QWizard):
    """Wizard with 5 pages: select -> validate -> config -> merge -> export."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("COCO Dataset Merger — Assistente")
        self.setMinimumSize(700, 500)

        self.addPage(TelaSelecao(self))
        self.addPage(TelaPremerge(self))
        self.addPage(TelaConfig(self))
        self.addPage(TelaMerge(self))
        self.addPage(TelaExport(self))

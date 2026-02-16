"""Tela 1 - Seleção dos arquivos .zip e diretório de trabalho."""

from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWizardPage,
)

from infra.persistence import load_last_paths


class TelaSelecao(QWizardPage):
    """Page 1: Select dataset A, B and work directory."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Seleção dos Datasets")
        self.setSubTitle("Escolha os dois arquivos .zip (Roboflow) e o diretório de trabalho.")

        layout = QVBoxLayout(self)

        group = QGroupBox("Arquivos")
        form = QFormLayout(group)

        self._line_a = QLineEdit()
        self._line_a.setPlaceholderText("Nenhum arquivo selecionado")
        self._line_a.setReadOnly(True)
        btn_a = QPushButton("Selecionar Dataset A (.zip)")
        btn_a.clicked.connect(self._on_select_a)
        form.addRow(btn_a, self._line_a)

        self._line_b = QLineEdit()
        self._line_b.setPlaceholderText("Nenhum arquivo selecionado")
        self._line_b.setReadOnly(True)
        btn_b = QPushButton("Selecionar Dataset B (.zip)")
        btn_b.clicked.connect(self._on_select_b)
        form.addRow(btn_b, self._line_b)

        self._line_workdir = QLineEdit()
        last = load_last_paths()
        self._line_workdir.setText(last.get("workdir", self._default_workdir()))
        btn_workdir = QPushButton("Diretório de trabalho")
        btn_workdir.clicked.connect(self._on_select_workdir)
        form.addRow(btn_workdir, self._line_workdir)

        layout.addWidget(group)

        self.registerField("zip_a*", self._line_a)
        self.registerField("zip_b*", self._line_b)
        self.registerField("workdir*", self._line_workdir)

    def _default_workdir(self) -> str:
        from infra.filesystem import get_project_root
        return str(get_project_root() / "workdir")

    def _on_select_a(self):
        last = load_last_paths()
        initial = last.get("zip_a_dir", str(Path.home() / "Downloads"))
        path, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Dataset A",
            initial,
            "ZIP (*.zip);;Todos (*)",
        )
        if path:
            self._line_a.setText(path)
            from infra.persistence import save_last_paths
            save_last_paths({**last, "zip_a_dir": str(Path(path).parent)})

    def _on_select_b(self):
        last = load_last_paths()
        initial = last.get("zip_b_dir", str(Path.home() / "Downloads"))
        path, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Dataset B",
            initial,
            "ZIP (*.zip);;Todos (*)",
        )
        if path:
            self._line_b.setText(path)
            from infra.persistence import save_last_paths
            save_last_paths({**last, "zip_b_dir": str(Path(path).parent)})

    def _on_select_workdir(self):
        last = load_last_paths()
        initial = last.get("workdir", str(Path.home() / "Downloads"))
        path = QFileDialog.getExistingDirectory(self, "Diretório de trabalho", initial)
        if path:
            self._line_workdir.setText(path)
            from infra.persistence import save_last_paths
            save_last_paths({**last, "workdir": path})

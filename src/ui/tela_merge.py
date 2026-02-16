"""Tela 4 - Executar merge, progresso, validação pós-merge e correções."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWizardPage,
)


class TelaMerge(QWizardPage):
    """Page 4: Run merge, show progress, validate and offer fixes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Executar Merge")
        self.setSubTitle("Merge dos datasets e validação do resultado.")

        layout = QVBoxLayout(self)

        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        layout.addWidget(self._progress)

        self._label_log = QLabel("")
        self._label_log.setWordWrap(True)
        layout.addWidget(self._label_log)

        self._label_status = QLabel("Clique em 'Executar Merge' para iniciar.")
        self._label_status.setWordWrap(True)
        layout.addWidget(self._label_status)

        self._label_exec_status = QLabel("")
        self._label_exec_status.setWordWrap(True)
        self._label_exec_status.setStyleSheet("font-family: monospace; padding: 4px;")
        layout.addWidget(self._label_exec_status)

        self._table = QTableWidget()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(["Severidade", "Split", "Código", "Mensagem", "Item ID"])
        layout.addWidget(self._table)

        btn_layout = QVBoxLayout()
        self._btn_run = QPushButton("Executar Merge")
        self._btn_run.clicked.connect(self._on_run_merge)
        btn_layout.addWidget(self._btn_run)

        self._chk_apply_fixes = QCheckBox("Aplicar correções sugeridas ao dataset final")
        self._chk_apply_fixes.setChecked(True)
        btn_layout.addWidget(self._chk_apply_fixes)

        layout.addLayout(btn_layout)

        self._merged_path: Path | None = None
        self._postmerge_issues: list = []
        self._merged = False

    def initializePage(self):
        self._merged = False
        self._merged_path = None
        self._postmerge_issues = []
        self._progress.setValue(0)
        self._label_log.setText("")
        self._label_status.setText("Clique em 'Executar Merge' para iniciar.")
        self._label_exec_status.setText("")
        self._table.setRowCount(0)

    def _on_run_merge(self):
        from domain.merge_engine import merge_datasets
        from infra.zip_importer import extract_zip

        zip_a = self.wizard().field("zip_a")
        zip_b = self.wizard().field("zip_b")
        workdir_str = self.wizard().field("workdir")
        if not zip_a or not zip_b or not workdir_str:
            QMessageBox.warning(
                self,
                "Erro",
                "Preencha a Tela 1 com os dois arquivos .zip e o diretório de trabalho.",
            )
            return

        workdir = Path(workdir_str)
        workdir.mkdir(parents=True, exist_ok=True)

        # Usar dados da Tela 2 se disponíveis; senão extrair agora
        state = getattr(self.wizard(), "_merge_state", {})
        ext_a = state.get("extracted_a")
        ext_b = state.get("extracted_b")
        if not ext_a or not ext_b:
            self._label_exec_status.setText("• Extração Dataset A: em execução...")
            from PySide6.QtWidgets import QApplication
            QApplication.processEvents()
            exec_status = []
            try:
                ext_a = extract_zip(Path(zip_a), workdir, "A")
                exec_status.append("• Extração Dataset A: OK")
                self._label_exec_status.setText("\n".join(exec_status))
                QApplication.processEvents()
                ext_b = extract_zip(Path(zip_b), workdir, "B")
                exec_status.append("• Extração Dataset B: OK")
                state = getattr(self.wizard(), "_merge_state", None) or {}
                if not hasattr(self.wizard(), "_merge_state"):
                    self.wizard()._merge_state = {}
                self.wizard()._merge_state["extracted_a"] = ext_a
                self.wizard()._merge_state["extracted_b"] = ext_b
                self._label_exec_status.setText("\n".join(exec_status))
            except Exception as e:
                exec_status.append(f"• Extração: FALHA — {e}")
                self._label_exec_status.setText("\n".join(exec_status))
                QMessageBox.critical(self, "Erro ao extrair", str(e))
                return

        prev = self._label_exec_status.text()
        sep = "\n" if prev else ""
        self._label_exec_status.setText(prev + sep + "• Merge: em execução...")
        from PySide6.QtWidgets import QApplication
        QApplication.processEvents()

        from infra.filesystem import get_outputs_dir
        output_root = get_outputs_dir() / "merged"

        config_page = self.wizard().page(2)
        cat_strategy = config_page._combo_category.currentData() or "unite_by_name"
        cat_start = config_page._combo_category_start.currentData()
        if cat_start is None:
            cat_start = 0  # DETR default
        name_strategy = config_page._combo_name.currentData() or "prefix"

        self._progress.setValue(20)
        self._label_log.setText("Executando merge...")

        try:
            self._merged_path, self._postmerge_issues = merge_datasets(
                ext_a,
                ext_b,
                output_root,
                category_strategy=cat_strategy,
                category_start=cat_start,
                name_strategy=name_strategy,
            )
        except Exception as e:
            self._label_exec_status.setText(f"• Merge: FALHA — {e}")
            QMessageBox.critical(self, "Erro", str(e))
            self._progress.setValue(0)
            return

        prev = self._label_exec_status.text().replace("em execução...", "OK")
        self._label_exec_status.setText(prev)
        self._progress.setValue(80)
        if not hasattr(self.wizard(), "_merge_state"):
            self.wizard()._merge_state = {}
        self.wizard()._merge_state["merged_path"] = str(self._merged_path)
        self.wizard()._merge_state["postmerge_issues"] = self._postmerge_issues

        # Apply fixes if requested
        if self._chk_apply_fixes.isChecked() and self._postmerge_issues:
            from domain.fix_engine import apply_fixes_to_split
            for sn in ["train", "valid", "test"]:
                sp = output_root / sn
                if sp.is_dir():
                    apply_fixes_to_split(sp, safe=True, medium=False, high=False)
            # Re-validate
            from domain.validation_engine import validate_coco_split
            from infra.zip_importer import load_coco_json
            self._postmerge_issues = []
            for sn in ["train", "valid", "test"]:
                sp = output_root / sn
                if sp.is_dir():
                    data = load_coco_json(sp / "_annotations.coco.json")
                    if data:
                        self._postmerge_issues.extend(validate_coco_split(data, sp, sn))

        self._populate_table()
        self._progress.setValue(100)
        self._merged = True
        prev = self._label_exec_status.text()
        self._label_exec_status.setText(prev + "\n• Validação pós-merge: OK")
        self._label_log.setText(f"Merge concluído: {self._merged_path}")
        from domain.validation_engine import Severity
        n_err = sum(1 for i in self._postmerge_issues if getattr(i, "severity", None) == Severity.ERROR)
        self._label_status.setText(f"Problemas pós-merge: {len(self._postmerge_issues)} (erros: {n_err})")
        self.completeChanged.emit()

    def _populate_table(self):
        self._table.setRowCount(len(self._postmerge_issues))
        for r, i in enumerate(self._postmerge_issues):
            sev = i.severity.value if hasattr(i.severity, "value") else str(i.severity)
            self._table.setItem(r, 0, QTableWidgetItem(sev))
            self._table.setItem(r, 1, QTableWidgetItem(i.split))
            self._table.setItem(r, 2, QTableWidgetItem(i.code))
            self._table.setItem(r, 3, QTableWidgetItem(i.message))
            self._table.setItem(r, 4, QTableWidgetItem(str(i.item_id) if i.item_id is not None else ""))

    def isComplete(self):
        return self._merged

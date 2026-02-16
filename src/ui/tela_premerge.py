"""Tela 2 - Descompactar, validar e mostrar problemas pré-merge."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWizardPage,
)


class TelaPremerge(QWizardPage):
    """Page 2: Extract, validate, show issues, offer fixes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Validação Pré-Merge")
        self.setSubTitle("Datasets extraídos. Revise os problemas e aplique correções se necessário.")

        layout = QVBoxLayout(self)

        self._label_status = QLabel("Clique em 'Extrair e Validar' para processar os datasets.")
        self._label_status.setWordWrap(True)
        layout.addWidget(self._label_status)

        self._label_exec_status = QLabel("")
        self._label_exec_status.setWordWrap(True)
        self._label_exec_status.setStyleSheet("font-family: monospace; padding: 4px;")
        layout.addWidget(self._label_exec_status)

        self._table = QTableWidget()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(["Severidade", "Split", "Código", "Mensagem", "Item ID"])
        self._table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self._table)

        btn_layout = QHBoxLayout()
        self._btn_extract = QPushButton("Extrair e Validar")
        self._btn_extract.clicked.connect(self._on_extract_validate)
        btn_layout.addWidget(self._btn_extract)

        self._btn_safe = QPushButton("Aplicar correções seguras")
        self._btn_safe.clicked.connect(self._on_apply_safe)
        self._btn_safe.setEnabled(False)
        btn_layout.addWidget(self._btn_safe)

        self._chk_medium = QCheckBox("Incluir correções de risco médio")
        btn_layout.addWidget(self._chk_medium)

        self._btn_continue = QPushButton("Continuar mesmo assim")
        def _force():
            self._force_continue = True
            self.completeChanged.emit()
        self._btn_continue.clicked.connect(_force)
        self._btn_continue.setEnabled(False)
        btn_layout.addWidget(self._btn_continue)

        layout.addLayout(btn_layout)

        self._extracted_a = None
        self._extracted_b = None
        self._issues: list = []
        self._output_dir: Path | None = None
        self._force_continue = False

    def initializePage(self):
        zip_a = self.wizard().field("zip_a")
        zip_b = self.wizard().field("zip_b")
        workdir = self.wizard().field("workdir")
        if not zip_a or not zip_b or not workdir:
            self._label_status.setText("Preencha a Tela 1 antes de continuar.")
            return
        self._label_status.setText(
            "Clique em 'Extrair e Validar' para extrair os ZIPs e validar. "
            "Obrigatório antes de continuar para a Tela 3."
        )
        self._table.setRowCount(0)
        self._label_exec_status.setText("")
        self._extracted_a = None
        self._extracted_b = None
        self._issues = []
        self._force_continue = False

    def _on_extract_validate(self):
        from infra.zip_importer import extract_zip
        from domain.validation_engine import validate_extracted_dataset, has_blocking_errors
        from infra.zip_importer import load_coco_json
        from infra.reporting import write_report, append_log

        zip_a = self.wizard().field("zip_a")
        zip_b = self.wizard().field("zip_b")
        workdir = Path(self.wizard().field("workdir"))

        if not zip_a or not zip_b:
            QMessageBox.warning(self, "Erro", "Selecione os dois arquivos .zip na Tela 1.")
            return

        workdir.mkdir(parents=True, exist_ok=True)
        self._label_exec_status.setText("• Extração Dataset A: em execução...")

        status_lines = []
        try:
            self._extracted_a = extract_zip(Path(zip_a), workdir, "A")
            status_lines.append("• Extração Dataset A: OK")
        except Exception as e:
            status_lines.append(f"• Extração Dataset A: FALHA — {e}")
            QMessageBox.critical(self, "Erro ao extrair", str(e))
            self._label_exec_status.setText("\n".join(status_lines))
            return

        self._label_exec_status.setText("• Extração Dataset B: em execução...")
        from PySide6.QtWidgets import QApplication
        QApplication.processEvents()
        try:
            self._extracted_b = extract_zip(Path(zip_b), workdir, "B")
            status_lines.append("• Extração Dataset B: OK")
        except Exception as e:
            status_lines.append(f"• Extração Dataset B: FALHA — {e}")
            QMessageBox.critical(self, "Erro ao extrair", str(e))
            self._label_exec_status.setText("\n".join(status_lines))
            return

        status_lines.append("• Validação: em execução...")
        self._label_exec_status.setText("\n".join(status_lines))
        QApplication.processEvents()

        self._output_dir = workdir.parent
        append_log(self._output_dir, "Extração concluída")

        from infra.persistence import save_last_paths, load_last_paths
        save_last_paths({**load_last_paths(), "workdir": str(workdir)})

        all_issues = []
        for ext, label in [(self._extracted_a, "A"), (self._extracted_b, "B")]:
            issues = validate_extracted_dataset(
                ext.root_path,
                ext.splits,
                load_coco_json,
            )
            for i in issues:
                i.extra["dataset"] = label
            all_issues.extend(issues)

        self._issues = all_issues
        write_report(self._output_dir, all_issues)

        # Store in wizard for later (setProperty pode perder objetos Python; usar atributo)
        if not hasattr(self.wizard(), "_merge_state"):
            self.wizard()._merge_state = {}
        self.wizard()._merge_state["extracted_a"] = self._extracted_a
        self.wizard()._merge_state["extracted_b"] = self._extracted_b
        self.wizard()._merge_state["premerge_issues"] = all_issues

        self._populate_table()
        self._btn_safe.setEnabled(True)
        self._btn_continue.setEnabled(True)

        status_lines.append("• Validação: OK")
        self._label_exec_status.setText("\n".join(status_lines))

        if self._extracted_a.splits or self._extracted_b.splits:
            sa = f"Dataset A: {', '.join(self._extracted_a.split_names)}" if self._extracted_a.splits else "A: sem splits"
            sb = f"Dataset B: {', '.join(self._extracted_b.split_names)}" if self._extracted_b.splits else "B: sem splits"
            self._label_status.setText(f"{sa}\n{sb}\nProblemas: {len(all_issues)} (erros: {sum(1 for i in all_issues if i.severity.value == 'error')})")
        else:
            self._label_status.setText("Nenhum split train/valid/test encontrado. Verifique o formato do ZIP.")

    def _populate_table(self):
        self._table.setRowCount(len(self._issues))
        for r, i in enumerate(self._issues):
            self._table.setItem(r, 0, QTableWidgetItem(i.severity.value))
            self._table.setItem(r, 1, QTableWidgetItem(i.split))
            self._table.setItem(r, 2, QTableWidgetItem(i.code))
            self._table.setItem(r, 3, QTableWidgetItem(i.message))
            self._table.setItem(r, 4, QTableWidgetItem(str(i.item_id) if i.item_id is not None else ""))

    def _on_apply_safe(self):
        from domain.fix_engine import apply_fixes_to_dataset

        if not self._extracted_a or not self._extracted_b:
            return

        for ext in [self._extracted_a, self._extracted_b]:
            split_names = [s.name for s in ext.splits]
            ok, msgs = apply_fixes_to_dataset(
                ext.root_path,
                split_names,
                safe=True,
                medium=self._chk_medium.isChecked(),
                high=False,
            )
            if ok:
                self._label_status.setText("Correções aplicadas. Execute 'Extrair e Validar' novamente para reverificar.")
        self._on_extract_validate()

    def isComplete(self):
        if not self._extracted_a or not self._extracted_b:
            return False
        if not self._extracted_a.splits and not self._extracted_b.splits:
            return False
        from domain.validation_engine import has_blocking_errors
        if has_blocking_errors(self._issues) and not self._force_continue:
            return False
        return True

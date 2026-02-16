"""Tela 5 - Exportar dataset final e gerar relatório."""

import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWizardPage,
)


class TelaExport(QWizardPage):
    """Page 5: Export final dataset and generate report."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Exportar")
        self.setSubTitle("Salve o dataset final e gere report.json e run.log.")

        layout = QVBoxLayout(self)

        group = QGroupBox("Saída")
        form = QFormLayout(group)
        self._line_output = QLineEdit()
        self._line_output.setPlaceholderText("Diretório de saída")
        btn_output = QPushButton("Selecionar diretório")
        btn_output.clicked.connect(self._on_select_output)
        form.addRow(btn_output, self._line_output)

        self._chk_zip = QCheckBox("Gerar também .zip do dataset final")
        self._chk_zip.setChecked(True)
        form.addRow(self._chk_zip)

        layout.addWidget(group)

        self._label_exec_status = QLabel("")
        self._label_exec_status.setWordWrap(True)
        self._label_exec_status.setStyleSheet("font-family: monospace; padding: 4px;")
        layout.addWidget(QLabel("Status de execução:"))
        layout.addWidget(self._label_exec_status)

        self._btn_export = QPushButton("Exportar")
        self._btn_export.clicked.connect(self._on_export)
        layout.addWidget(self._btn_export)

        self._label_status = QLabel("")
        self._label_status.setWordWrap(True)
        layout.addWidget(self._label_status)

        self._exported = False

    def initializePage(self):
        from infra.persistence import load_last_paths
        last = load_last_paths()
        if last.get("output_dir"):
            self._line_output.setText(last["output_dir"])
        else:
            from infra.filesystem import get_outputs_dir
            default_out = get_outputs_dir()
            self._line_output.setText(str(default_out))
        self._label_exec_status.setText("")
        self._exported = False

    def _on_select_output(self):
        from infra.persistence import load_last_paths, save_last_paths
        last = load_last_paths()
        from infra.filesystem import get_outputs_dir
        initial = last.get("output_dir", str(get_outputs_dir()))
        path = QFileDialog.getExistingDirectory(self, "Diretório de saída", initial)
        if path:
            self._line_output.setText(path)
            save_last_paths({**last, "output_dir": path})

    def _on_export(self):
        from infra.persistence import load_last_paths, save_last_paths

        state = getattr(self.wizard(), "_merge_state", {})
        merged = state.get("merged_path")
        if not merged:
            self._label_exec_status.setText("• Export: FALHA — Execute o merge na Tela 4 primeiro.")
            QMessageBox.warning(self, "Erro", "Execute o merge na Tela 4 primeiro.")
            return

        out_dir = self._line_output.text().strip()
        if not out_dir:
            self._label_exec_status.setText("• Export: FALHA — Selecione o diretório de saída.")
            QMessageBox.warning(self, "Erro", "Selecione o diretório de saída.")
            return

        self._label_exec_status.setText("• Cópia do dataset: em execução...")
        from PySide6.QtWidgets import QApplication
        QApplication.processEvents()

        out_path = Path(out_dir)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        final_dir = out_path / f"merged_{ts}"
        final_dir.mkdir(parents=True, exist_ok=True)

        merged_path = Path(merged)
        # Copy structure
        for split in ["train", "valid", "test"]:
            src = merged_path / split
            if src.is_dir():
                dst = final_dir / split
                shutil.copytree(src, dst, dirs_exist_ok=True)

        # report.json
        from domain.validation_engine import Severity
        issues = state.get("postmerge_issues", [])
        report = {
            "timestamp": datetime.now().isoformat(),
            "merge_output": str(merged_path),
            "final_output": str(final_dir),
            "issues": [i.to_dict() for i in issues],
            "issue_summary": {
                "error": sum(1 for i in issues if getattr(i, "severity", None) == Severity.ERROR),
                "warning": sum(1 for i in issues if getattr(i, "severity", None) == Severity.WARNING),
                "info": sum(1 for i in issues if getattr(i, "severity", None) == Severity.INFO),
            },
        }
        with open(final_dir / "report.json", "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        # run.log
        from infra.reporting import append_log
        append_log(final_dir, f"Export concluído: {final_dir}")

        exec_status = ["• Cópia do dataset: OK", "• report.json: OK", "• run.log: OK"]
        self._label_exec_status.setText("\n".join(exec_status))
        QApplication.processEvents()

        if self._chk_zip.isChecked():
            from infra.filesystem import get_output_zip_dir
            zip_dir = get_output_zip_dir()
            zip_dir.mkdir(parents=True, exist_ok=True)
            zip_path = zip_dir / f"merged_{ts}.zip"
            self._label_exec_status.setText("\n".join(exec_status + ["• ZIP: em execução..."]))
            QApplication.processEvents()
            try:
                with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                    for f in final_dir.rglob("*"):
                        if f.is_file():
                            zf.write(f, f.relative_to(final_dir))
                exec_status.append("• ZIP: OK")
                self._label_status.setText(f"Exportado: {final_dir}\nZIP: {zip_path}")
            except Exception as e:
                exec_status.append(f"• ZIP: FALHA — {e}")
                self._label_status.setText(f"Exportado: {final_dir}\nZIP não gerado: {e}")
        else:
            self._label_status.setText(f"Exportado: {final_dir}\nreport.json e run.log gerados.")

        self._label_exec_status.setText("\n".join(exec_status))
        save_last_paths({**load_last_paths(), "output_dir": str(out_path)})
        self._exported = True
        self.completeChanged.emit()
        QMessageBox.information(self, "Sucesso", "Dataset exportado com sucesso.")

    def isComplete(self):
        return self._exported

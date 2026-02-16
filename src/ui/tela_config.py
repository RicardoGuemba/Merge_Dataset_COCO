"""Tela 3 - Configurar estratégia de merge."""

from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QVBoxLayout,
    QWizardPage,
)

from domain.merge_engine import (
    CATEGORY_STRATEGY_UNITE,
    CATEGORY_STRATEGY_SEPARATE,
    CATEGORY_STRATEGY_MANUAL,
    NAME_STRATEGY_PREFIX,
    NAME_STRATEGY_UUID,
)


class TelaConfig(QWizardPage):
    """Page 3: Configure merge strategy."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Configurar Merge")
        self.setSubTitle("Defina como unir categorias, nomes e IDs.")

        layout = QVBoxLayout(self)

        group = QGroupBox("Estratégia de categorias")
        form = QFormLayout(group)
        self._combo_category = QComboBox()
        self._combo_category.addItem("Unir por nome (lower/trim)", CATEGORY_STRATEGY_UNITE)
        self._combo_category.addItem("Manter separado (A:/B:)", CATEGORY_STRATEGY_SEPARATE)
        self._combo_category.addItem("Mapeamento manual", CATEGORY_STRATEGY_MANUAL)
        form.addRow("Estratégia:", self._combo_category)

        self._combo_category_start = QComboBox()
        self._combo_category_start.addItem("Compatível DETR (0-index)", 0)
        self._combo_category_start.addItem("Compatível COCO (IDs começam em 1)", 1)
        self._combo_category_start.setCurrentIndex(0)  # DETR como default
        form.addRow("category_id:", self._combo_category_start)

        layout.addWidget(group)

        group2 = QGroupBox("Nomes de imagens")
        form2 = QFormLayout(group2)
        self._combo_name = QComboBox()
        self._combo_name.addItem("Prefixo do dataset + nome original", NAME_STRATEGY_PREFIX)
        self._combo_name.addItem("UUID curto", NAME_STRATEGY_UUID)
        form2.addRow("Estratégia:", self._combo_name)
        layout.addWidget(group2)


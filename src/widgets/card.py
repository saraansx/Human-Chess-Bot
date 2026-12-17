from PyQt6.QtWidgets import QFrame, QVBoxLayout, QLabel, QHBoxLayout
from PyQt6.QtCore import Qt

class Card(QFrame):

    def __init__(self, title: str = None, parent=None):
        super().__init__(parent)
        self.setObjectName("card")

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(14, 12, 14, 14)
        self._layout.setSpacing(10)

        if title:
            title_label = QLabel(title.upper())
            title_label.setObjectName("title")
            self._layout.addWidget(title_label)
            self._layout.addSpacing(2)

    def addWidget(self, widget, stretch=0):
        self._layout.addWidget(widget, stretch)

    def addLayout(self, layout, stretch=0):
        self._layout.addLayout(layout, stretch)

    def addSpacing(self, size: int):
        self._layout.addSpacing(size)

    def addStretch(self, stretch: int = 1):
        self._layout.addStretch(stretch)

    def setSpacing(self, spacing: int):
        self._layout.setSpacing(spacing)

class StatusCard(QFrame):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(14)

        self.status_label = self._create_metric("Status", "Inactive")
        self.status_value.setObjectName("statusInactive")
        layout.addLayout(self.status_label)

        self._add_separator(layout)

        self.eval_label = self._create_metric("Eval", "-")
        layout.addLayout(self.eval_label)

        self._add_separator(layout)

        self.wdl_label = self._create_metric("WDL", "-")
        layout.addLayout(self.wdl_label)

        self._add_separator(layout)

        self.material_label = self._create_metric("Material", "-")
        layout.addLayout(self.material_label)

        self._add_separator(layout)

        self.bot_acc_label = self._create_metric("Bot Acc", "-")
        layout.addLayout(self.bot_acc_label)

        self._add_separator(layout)

        self.opp_acc_label = self._create_metric("Opp Acc", "-")
        layout.addLayout(self.opp_acc_label)

        layout.addStretch()

    def _create_metric(self, label_text: str, initial_value: str):
        layout = QHBoxLayout()
        layout.setSpacing(6)

        label = QLabel(label_text)
        label.setObjectName("metricLabel")

        value = QLabel(initial_value)

        layout.addWidget(label)
        layout.addWidget(value)

        attr_name = label_text.lower().replace(":", "").replace(" ", "_") + "_value"
        attr_name = attr_name.replace(".", "")
        setattr(self, attr_name.replace("_value", "") + "_value", value)

        return layout

    def _add_separator(self, layout):
        sep = QFrame()
        sep.setObjectName("sep")
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setFixedWidth(1)
        layout.addWidget(sep)

    def set_status(self, text: str, is_running: bool):
        self.status_value.setText(text)
        if is_running:
            self.status_value.setObjectName("statusRunning")
        else:
            self.status_value.setObjectName("statusInactive")

        self.status_value.style().unpolish(self.status_value)
        self.status_value.style().polish(self.status_value)

    def set_eval(self, text: str):
        self.eval_value.setText(text)
        if text.startswith("+") or text.startswith("M"):
            self.eval_value.setObjectName("evalPositive")
        elif text.startswith("-") or text.startswith("-M"):
            self.eval_value.setObjectName("evalNegative")
        else:
            self.eval_value.setObjectName("evalNeutral")
        self.eval_value.style().unpolish(self.eval_value)
        self.eval_value.style().polish(self.eval_value)

    def set_wdl(self, text: str):
        self.wdl_value.setText(text)

    def set_material(self, text: str):
        self.material_value.setText(text)
        if text.startswith("+"):
            self.material_value.setObjectName("evalPositive")
        elif text.startswith("-"):
            self.material_value.setObjectName("evalNegative")
        else:
            self.material_value.setObjectName("evalNeutral")
        self.material_value.style().unpolish(self.material_value)
        self.material_value.style().polish(self.material_value)

    def set_bot_accuracy(self, text: str):
        self.bot_acc_value.setText(text)

    def set_opponent_accuracy(self, text: str):
        self.opp_acc_value.setText(text)

    def reset(self):
        self.set_status("Inactive", False)
        self.eval_value.setText("-")
        self.eval_value.setObjectName("evalNeutral")
        self.wdl_value.setText("-")
        self.material_value.setText("-")
        self.material_value.setObjectName("evalNeutral")
        self.bot_acc_value.setText("-")
        self.opp_acc_value.setText("-")

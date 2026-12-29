"""La domanda prima di un'azione da cui è difficile tornare indietro."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox, QPushButton, QWidget

from launcher.i18n import tr


def confirm(
    parent: QWidget, title: str, message: str, action: str, cancel: str | None = None
) -> bool:
    """Vero solo se si preme il pulsante action. La prima riga di message è la domanda.

    I pulsanti dicono che cosa fanno: quelli pronti di Qt sono Yes e No, in inglese.
    """
    question, _, details = message.partition("\n")
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setTextFormat(Qt.TextFormat.PlainText)  # un nome come "<b>" resta com'è
    box.setText(question)
    box.setInformativeText(details.strip())
    confirmed = QPushButton(action)
    confirmed.setObjectName("danger")  # prima di aggiungerlo: lo stile si applica allora
    box.addButton(confirmed, QMessageBox.ButtonRole.AcceptRole)
    refused = box.addButton(cancel or tr("Annulla"), QMessageBox.ButtonRole.RejectRole)
    # Invio ed Esc rispondono no: si premono facilmente per sbaglio.
    box.setDefaultButton(refused)
    box.setEscapeButton(refused)
    box.exec()
    return box.clickedButton() is confirmed

"""Screen readers: every control Kutu shows has a spoken name, in every state and language.

Windows screen readers (Narrator, NVDA) ask Qt what each control is called; a button that only shows an
icon, or a field with only a grey placeholder, would otherwise be read as just "button" or "edit".
"""
import pytest
from PySide6.QtGui import QAccessible
from PySide6.QtWidgets import QAbstractButton, QAbstractSpinBox, QComboBox, QLineEdit, QWidget

from kutu_app import ui
from kutu_app.i18n import STRINGS

from test_text_fit import SIZE, _name, states


def spoken(w: QWidget) -> str:
    iface = QAccessible.queryAccessibleInterface(w)
    return (iface.text(QAccessible.Name) if iface else "") or ""


def interactive(w: QWidget) -> bool:
    if not w.isVisible() or not w.isEnabled():
        return False
    if isinstance(w, (QAbstractButton, QLineEdit, QComboBox, QAbstractSpinBox)):
        return True
    if type(w).__name__ in ("HistoryRow", "FileRow"):  # reached with the arrow keys
        return True
    return w.focusPolicy() != ui.Qt.NoFocus and w.focusPolicy() != ui.Qt.ClickFocus and type(w).__name__ not in (
        "QScrollArea", "QListView", "QTextEdit", "QPlainTextEdit", "QAbstractScrollArea")


def unnamed(root: QWidget) -> list[str]:
    out = []
    for w in root.findChildren(QWidget):
        # drop-downs and fields need their own name: the current value or a grey hint isn't one
        # (Qt on Linux reports a drop-down's value as its name; on Windows it reports the name we set)
        own = isinstance(w, (QComboBox, QLineEdit))
        if interactive(w) and not (w.accessibleName() if own else spoken(w)).strip(" ·…✓✕×+-"):
            out.append(f"{_name(w, root)} ({type(w).__name__})")
    return out


@pytest.mark.parametrize("lang", ["en", "ru"])
def test_every_control_has_a_spoken_name(lang, window, pump, server, media, tmp_path):
    w = window
    w.t = ui.Tr(lang)
    w.retranslate()
    w.resize(*SIZE)
    pump(0.3)
    problems = []
    for label in states(w, pump, server, media, tmp_path):
        problems += [f"{label}: {p}" for p in unnamed(w)]
    problems = list(dict.fromkeys(problems))
    assert not problems, "Controls a screen reader can't name:\n" + "\n".join(problems)


def test_tooltips_are_not_read_twice(window, pump):
    w = window
    for b in (w.gear_btn, w.back_btn):
        iface = QAccessible.queryAccessibleInterface(b)
        assert iface.text(QAccessible.Name) and not iface.text(QAccessible.Description).strip()

from PySide6.QtGui import QIcon

from launcher.ui.icons import APP_ICON


def test_icon_has_every_size_windows_uses():
    sizes = {size.width() for size in QIcon(str(APP_ICON)).availableSizes()}
    assert sizes == {16, 24, 32, 48, 64, 128, 256}

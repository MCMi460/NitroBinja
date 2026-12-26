# BinaryNinja
from binaryninja       import execute_on_main_thread
from binaryninjaui     import UIContext
# Qt
from PySide6.QtCore    import Qt
from PySide6.QtWidgets import QLabel
from PySide6.QtGui     import QMouseEvent
# Python
from pathlib           import Path
from platform          import system
from subprocess        import run as console

# Global variable
status = None

# Custom QLabel
class StatusLabel(QLabel):
    @staticmethod
    def open_path(path:Path) -> None:
        if system() == "Windows":
            console([
                "start",
                path.resolve()
            ])
        else:
            console([
                "open",
                path.resolve()
            ])

    def __init__(self, *args, workshop_path:Path = None, **kwargs) -> None:
        # Store the file path
        self.workshop_path = workshop_path

        # Call the parent initializer
        super().__init__(*args, **kwargs)

        # Set the pointer hand cursor thingy
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mouseReleaseEvent(self, event:QMouseEvent) -> None:
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            if self.workshop_path is not None:
                self.open_path(self.workshop_path)

def update_status(text:str | None = None, path:Path | None = None) -> None:
    def update():
        global status

        # Collect the UIContext
        ctx = next(iter(UIContext.allContexts()), None)
        assert ctx is not None

        # Collect Qt objects
        window = ctx.mainWindow()
        bar    = window.statusBar()

        # Handle the status update, create label if not existing yet
        if status is None and text is not None:
            status = StatusLabel(text, workshop_path = path)
            bar.addPermanentWidget(status)
        else:
            if text is not None:
                status.setText(text)
            else:
                bar.removeWidget(status)
                status = None

    # Push task off to the main thread
    execute_on_main_thread(update)

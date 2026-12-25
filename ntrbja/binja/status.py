# BinaryNinja
from binaryninja       import execute_on_main_thread
from binaryninjaui     import UIContext
# Qt
from PySide6.QtWidgets import QLabel

# Global variable
status = None

def update_status(text:str) -> None:
    def update():
        global status

        # Collect the UIContext
        ctx = UIContext.activeContext()
        assert ctx is not None

        # Collect Qt objects
        window = ctx.mainWindow()
        bar    = window.statusBar()

        # Handle the status update, create label if not existing yet
        if status is None:
            status = QLabel(text)
            bar.addPermanentWidget(status)
        else:
            status.setText(text)

    # Push task off to the main thread
    execute_on_main_thread(update)

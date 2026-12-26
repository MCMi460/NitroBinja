# Binja
from binaryninja       import *
from binaryninjaui     import *
# NitroBinja
from ..types           import classproperty
from ..util            import log_info, log_debug, log_warn, log_error, log_alert
# Qt
from PySide6.QtWidgets import *
from PySide6.QtGui     import *

class Shortcut:
    NAME:str = ""
    DESC:str = ""
    KEYS:str = ""

    # Virtual functions
    @staticmethod
    def function(view:BinaryView, address:int) -> None:
        raise NotImplementedError("abstract virtual function")

    # Helper functions
    @classmethod
    def action_helper(cls, context:PluginCommandContext) -> None:
        if context.binaryView is not None:
            cls.function(context.binaryView, context.address)
    @classproperty
    def ACTION(cls) -> str:
        return "NitroShortcut: %s" % cls.NAME

class ThumbFunc(Shortcut):
    NAME:str = "Create THUMB function"
    DESC:str = "Create and disassemble a THUMB function at this address"
    KEYS:str = "F12"

    @staticmethod
    def function(view:BinaryView, address:int) -> None:
        if view is None:
            return

        # Don't overwrite existing functions
        if view.get_function_at(address):
            log_warn("Function exists at that address already!")
            return

        function = view.create_user_function(
            address,
            view.platform.get_related_platform(
                Architecture["thumb2"]
            )
        )
        if function is not None:
            view.update_analysis()
            log_info("Created function at address 0x%x" % address)
        else:
            log_warn("Failed to create a function at 0x%x!" % address)

# https://docs.binary.ninja/dev/cookbook.html#plugin-development-ui
def register_shortcuts() -> None:
    # Fill shortcut list
    shortcuts:list[Shortcut] = [
        ThumbFunc
    ]

    # Register shortcuts
    for shortcut in shortcuts:
        PluginCommand.register_for_address(
            shortcut.NAME,
            shortcut.DESC,
            shortcut.function
        )

        # Add UIAction for hotkey
        UIAction.registerAction(
            shortcut.ACTION,
            QKeySequence(shortcut.KEYS)
        )
        UIActionHandler.globalActions().bindAction(
            shortcut.ACTION,
            UIAction(shortcut.action_helper)
        )
        Menu.mainMenu("Plugins").addAction(shortcut.ACTION, "Plugins")

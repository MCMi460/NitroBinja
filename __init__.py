from binaryninja            import BinaryViewType, PluginCommand, execute_on_main_thread
from binaryninjaui          import UIContext
from ntrbja.binja.view      import NitroModuleView, nitro_load_callback, NotificationListener
from ntrbja.binja.commands  import *
from ntrbja.binja.shortcuts import register_shortcuts

# Register the view
NitroModuleView.register()

# Add view finalized event callback
BinaryViewType.add_binaryview_finalized_event(nitro_load_callback)

# Add UIContextNotification event callbacks
notification_listener = NotificationListener()

# Add plugin commands
PluginCommand.register_global(
    "NitroBinja \\ Load NDS Workshop",
    "Loads an NDS workshop by directory lookup",
    search_load_workshop
)
PluginCommand.register_global(
    "NitroBinja \\ New NDS Workshop",
    "Creates an NDS workshop by ROM lookup",
    search_new_workshop
)
PluginCommand.register_global(
    "NitroBinja \\ Open module in Workshop",
    "Opens a module's view in the currently loaded Workshop",
    request_open_module
)

# Register shortcuts
register_shortcuts()

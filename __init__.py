from binaryninja            import PluginCommand, execute_on_main_thread
from ntrbja.binja.view      import NitroModuleView
from ntrbja.binja.commands  import *
from ntrbja.binja.shortcuts import register_shortcuts

# Register the view
NitroModuleView.register()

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

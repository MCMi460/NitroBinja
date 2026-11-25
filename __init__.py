from binaryninja           import BinaryViewType, PluginCommand
from ntrbja.binja.view     import NDSView, nitro_load_callback
from ntrbja.binja.commands import *

# Register the view
NDSView.register()

# Add view finalized event callback
BinaryViewType.add_binaryview_finalized_event(nitro_load_callback)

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

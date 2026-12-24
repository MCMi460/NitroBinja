# Binja
from binaryninja             import BinaryView, BinaryViewType, FileMetadata, execute_on_main_thread, log_debug, log_error
from binaryninjaui           import FileContext, UIContext
from binaryninja.interaction import get_large_choice_input
# NitroBinja
from .workshop         import NDSWorkshop
from .view             import NitroModuleView
from .module           import Module
from ..nitro.header    import NDSHeader, NDSiHeader
from ..nitro.nds       import NDS, NDSi
from ..types           import is_valid
# Qt
from PySide6.QtWidgets import QFileDialog
# Python
from pathlib           import Path

# Global NDSWorkshop
WORKSHOP:'NDSWorkshop' = None

def search_load_workshop():
    global WORKSHOP

    # Open Qt file dialog
    metadata_path, _ = QFileDialog.getOpenFileName(None, "Open NDS workshop", "", "NDS Workshop (workshop.json)")
    if not metadata_path:
        return

    # Load the workshop
    workshop = NDSWorkshop.load_workshop(Path(metadata_path).parent)

    # Set global and execute the view opening on the main thread
    WORKSHOP = workshop
    workshop.views_open += [0, 1] # ARM7 & ARM9
    execute_on_main_thread(open_views)

def search_new_workshop():
    global WORKSHOP

    # Open Qt file dialog
    rom_path, _ = QFileDialog.getOpenFileName(None, "Open NDS ROM", "", "NDS ROM (*.nds)")
    if not rom_path:
        return

    # Read the ROM
    rom_path = Path(rom_path)
    with open(rom_path, "rb") as file:
        data = file.read()

    # Load the NDS(i) file
    try:
        container = NDS
        if is_valid(NDSiHeader(data)):
            container = NDSi
        log_debug("Attempting ROM load...")
        nds = container(data)
        log_debug(f"Loaded ROM {nds.header.ROM_CODE} in {type(nds).__name__} mode")
    except Exception:
        log_error(traceback.format_exc())
        return
    log_debug("ROM load finished")

    workshop_path = rom_path.with_suffix(".ntrbja")
    if Path(workshop_path).exists():
        log_error("Workshop \"%s\" already exists!" % workshop_path)
        return

    # Create a new workshop with the ROM
    workshop = NDSWorkshop.new_workshop(nds, workshop_path)

    # Set global and execute the view opening on the main thread
    WORKSHOP = workshop
    workshop.views_open += [0, 1] # ARM7 & ARM9
    execute_on_main_thread(open_views)

def request_open_module():
    # Require WORKSHOP to be initialized
    assert WORKSHOP is not None

    # Ask for user input
    choice = get_large_choice_input(
        "Select Module",
        "Which module would you like to open?",
        [ NitroModuleView._extrapolate_name(
            Module(view.parent_view.read(view.parent_view.start, Module.Header.size()))
        ) for view in WORKSHOP.views ]
    )

    # Add choice and open it
    WORKSHOP.views_open.append(choice)
    execute_on_main_thread(open_views)

def open_views() -> None:
    # Require WORKSHOP to be initialized
    assert WORKSHOP is not None

    # Collect the UIContext
    ctx = UIContext.activeContext()
    assert ctx is not None

    # Add views to the window
    for idx in WORKSHOP.views_open:
        view = WORKSHOP.views[idx]
        fileCtx = FileContext(view.file, view, "", False, False)
        ctx.openFileContext(fileCtx)

    # Clear the view backlist
    WORKSHOP.views_open.clear()

# Binja
from binaryninja       import BinaryView, BinaryViewType, FileMetadata, execute_on_main_thread, log_debug, log_error
from binaryninjaui     import FileContext, UIContext
# NitroBinja
from .workshop         import NDSWorkshop
from .view             import NitroModuleView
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
    execute_on_main_thread(open_views)

def open_views() -> None:
    # Require WORKSHOP to be initialized
    assert WORKSHOP is not None

    # Add views to the window
    ctx = UIContext.activeContext()
    assert ctx is not None

    for view in (WORKSHOP.view_7, WORKSHOP.view_9):
        fileCtx = FileContext(view.file, view, "", False, False)
        ctx.openFileContext(fileCtx)

# Binja
from binaryninja       import log_debug, log_error
# NitroBinja
from .workshop         import NDSWorkshop
from ..nitro.header    import NDSHeader, NDSiHeader
from ..nitro.nds       import NDS, NDSi
from ..types           import is_valid
# Qt
from PySide6.QtWidgets import QFileDialog
# Python
from pathlib           import Path

def search_load_workshop():
    # Open Qt file dialog
    metadata_path, _ = QFileDialog.getOpenFileName(None, "Open NDS workshop", "", "NDS Workshop (workshop.json)")
    if not metadata_path:
        return

    # Load the workshop
    workshop = NDSWorkshop.load_workshop(Path(metadata_path).parent)

def search_new_workshop():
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

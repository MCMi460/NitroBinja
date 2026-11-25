# Binja
from binaryninja    import *
# NitroBinja
from .workshop      import NDSWorkshop
from ..nitro.nds    import NDS, NDSi
from ..nitro.header import NDSHeader, NDSiHeader
from ..types        import is_valid
# Python
from pathlib        import Path

class NDSView(BinaryView):
    name = "NTR"
    long_name = "Nitro DS format (.nds)"

    @classmethod
    def is_valid_for_data(cls, data:binaryview.BinaryView) -> bool:
        return is_valid(NDSHeader(data.read(data.start, NDSHeader.size())))

    def __init__(self, bv:binaryview.BinaryView) -> None:
        super().__init__(parent_view=bv, file_metadata=bv.file)

    def init(self) -> bool:
        return True

def nitro_load_callback(view:BinaryView):
    # Guard NTR callbacks
    if view.view_type != "NTR": return

    # Build workshop details
    rom_path      = Path(view.file.filename)
    workshop_path = rom_path.with_suffix(".ntrbja")
    metadata_path = workshop_path / "workshop.json"

    if workshop_path.is_dir() and metadata_path.is_file():
        # Load existing workshop
        NDSWorkshop.load_workshop(workshop_path)
    else:
        # Read the ROM
        with open(rom_path, "rb") as file:
            rom_data = file.read()

        # Load the NDS(i) file
        try:
            container = NDS
            if is_valid(NDSiHeader(rom_data)):
                container = NDSi
            log_debug("Attempting ROM load...")
            nds = container(rom_data)
            log_debug(f"Loaded ROM {nds.header.ROM_CODE} in {type(nds).__name__} mode")
        except Exception:
            log_error(traceback.format_exc())
            return
        log_debug("ROM load finished")

        # Create new workshop
        workshop = NDSWorkshop.new_workshop(nds, workshop_path)
        workshop.attach_view(view)

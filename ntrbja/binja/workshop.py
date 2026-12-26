# Binja
from binaryninja   import *
from binaryninjaui import FileContext
# NitroBinja
from .status       import update_status
from .module       import Module
from ..nitro.nds   import NDS, NDSi
from ..types       import is_valid, CPU
from ..util        import log_info, log_debug, log_warn, log_error, log_alert
# Python
from pathlib       import Path
from json          import dumps, loads

class NDSWorkshop:
    WORKSHOP_VERSION:int = 2

    # Static variables
    INSTANCE:'NDSWorkshop' = None

    @staticmethod
    def new_workshop(nds:NDS, workshop_path:Path) -> 'NDSWorkshop':
        assert isinstance(nds, NDS) and isinstance(workshop_path, Path)

        # Make directory and subdirectories if they don't already exist
        (workshop_path / "overlays").mkdir(parents = True, exist_ok = True)

        # ARM7
        arm7_module = Module(
            nds.arm7.raw,
            cpu     = CPU.ARM7,
            ram     = nds.header.ARM7_RAM,
            entry   = nds.header.ARM7_ENTRY
        )
        assert is_valid(arm7_module)
        with open(workshop_path / "ARM7.ntrm", "wb+") as file:
            file.write(arm7_module.save())

        # ARM9
        arm9_module = Module(
            nds.arm9.raw,
            cpu     = CPU.ARM9,
            ram     = nds.header.ARM9_RAM,
            entry   = nds.header.ARM9_ENTRY
        )
        assert is_valid(arm9_module)
        with open(workshop_path / "ARM9.ntrm", "wb+") as file:
            file.write(arm9_module.save())

        # Overlays
        for i, arm in enumerate((nds.arm7, nds.arm9)):
            for idx, entry in enumerate(arm.overlay_table):
                module = Module(
                    arm.overlays[idx],
                    cpu     = CPU(i),
                    id      = entry.ID,
                    ram     = entry.RAM_ADDRESS,
                    bss     = entry.BSS_SIZE
                )
                assert is_valid(module)
                with open(workshop_path / "overlays" / ("OVL%d_%03d.ntrm" % (CPU(i).value * 2 + 7, entry.ID)), "wb+") as file:
                    file.write(module.save())

        with open(workshop_path / "workshop.json", "w+") as file:
            file.write(dumps({
                "version":    NDSWorkshop.WORKSHOP_VERSION,
                "ovl7_count": len(nds.arm7.overlays),
                "ovl9_count": len(nds.arm9.overlays),
                "rom_code":   nds.header.ROM_CODE
            }, indent = 4))

        return NDSWorkshop.load_workshop(workshop_path)

    @staticmethod
    def load_workshop(workshop_path:Path) -> 'NDSWorkshop':
        assert isinstance(workshop_path, Path)

        with open(workshop_path / "workshop.json", "r") as file:
            metadata = loads(file.read())
        assert metadata["version"] == NDSWorkshop.WORKSHOP_VERSION

        return NDSWorkshop(workshop_path, metadata)

    def __init__(self, path:Path, metadata:dict) -> None:
        assert isinstance(path, Path) and isinstance(metadata, dict)

        # Initialize member variables
        self.path         = path
        self.rom_code     = metadata["rom_code"]
        self.ovl7_count   = metadata["ovl7_count"]
        self.ovl9_count   = metadata["ovl9_count"]
        self.paths        = []
        self.views        = []
        self.view_backlog = []

        # Fill modules
        self.paths.append(path / "ARM7.ntrm")
        self.paths.append(path / "ARM9.ntrm")
        for i in range(self.ovl7_count):
            self.paths.append(path / "overlays" / ("OVL7_%03d.ntrm" % i))
        for i in range(self.ovl9_count):
            self.paths.append(path / "overlays" / ("OVL9_%03d.ntrm" % i))

        # Update the status widget
        update_status("NDSWorkshop: %s" % self.rom_code, self.path)

    def attach_view(self, view:BinaryView) -> None:
        assert view is not None and view.view_type == "NTRM"
        self.views.append(view)

    def detach_view(self, view:BinaryView) -> bool:
        assert view is not None and view.view_type == "NTRM"
        if view in self.views:
            self.views.remove(view)
            return True
        return False

    # Doesn't actually do much of anything right now
    def close(self) -> None:
        # Detach views
        for view in self.views:
            self.detach_view(view)

        # Remove instance
        if self == self.INSTANCE:
            NDSWorkshop.INSTANCE = None

        # Update the status widget
        update_status()

    def __del__(self) -> None:
        self.close()

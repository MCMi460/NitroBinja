# Binja
from binaryninja   import *
from binaryninjaui import FileContext
# NitroBinja
from .module       import Module
from ..nitro.nds   import NDS, NDSi
from ..types       import is_valid, CPU
# Python
from pathlib       import Path
from json          import dumps, loads

# Global NDSWorkshop
WORKSHOP:'NDSWorkshop' = None

class NDSWorkshop:
    WORKSHOP_VERSION:int = 1

    # Static variables
    #modules:list[Module] = []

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
                "version": NDSWorkshop.WORKSHOP_VERSION,
                "ovl7_count": len(nds.arm7.overlays),
                "ovl9_count": len(nds.arm9.overlays)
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
        self.path       = path
        self.ovl7_count = metadata["ovl7_count"]
        self.ovl9_count = metadata["ovl9_count"]
        self.views      = []
        self.views_open = []

        # Fill modules
        self._add_module_from_path(path / "ARM7.ntrm")
        self._add_module_from_path(path / "ARM9.ntrm")
        for i in range(self.ovl7_count):
            self._add_module_from_path(path / "overlays" / ("OVL7_%03d.ntrm" % i))
        for i in range(self.ovl9_count):
            self._add_module_from_path(path / "overlays" / ("OVL9_%03d.ntrm" % i))

    def _add_module_from_path(self, path:Path) -> 'NitroModuleView':
        with open(path, "rb") as file:
            assert is_valid(Module(file.read()))
            module_view = load(str(path))
            assert module_view is not None and module_view.view_type == "NTRM"
            self.attach_view(module_view)
        return module_view

    def attach_view(self, view:BinaryView) -> None:
        self.views.append(view)

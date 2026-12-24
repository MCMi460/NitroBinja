# Binja
from binaryninja    import *
# NitroBinja
from .workshop      import NDSWorkshop
from .module        import Module
from ..nitro.nds    import NDS, NDSi
from ..nitro.header import NDSHeader, NDSiHeader
from ..types        import is_valid

class NitroModuleView(BinaryView):
    name = "NTRM"
    long_name = "Nitro DS Module format (.ntrm)"

    @classmethod
    def is_valid_for_data(cls, data:binaryview.BinaryView) -> bool:
        return is_valid(Module.Header(data.read(data.start, Module.Header.size())))

    def __init__(self, bv:binaryview.BinaryView) -> None:
        super().__init__(parent_view=bv, file_metadata=bv.file)

    @staticmethod
    def _extrapolate_name(module:Module) -> str:
        if module.id == 0xFFFFFFFF:
            return module.cpu.name
        return "OVL%d_%03d" % (module.cpu.value * 2 + 7, module.id)

    def init(self) -> bool:
        self.module = Module(self.parent_view.read(self.parent_view.start, self.parent_view.length))
        self.m_name = self._extrapolate_name(self.module)

        # Assign the BinaryView standards
        self.arch     = Architecture["armv7"]
        self.platform = self.arch.standalone_platform

        # Add spaces to memory map
        log_debug("Adding regions to memory map...")
        with self.file.undoable_transaction():
            # Add code
            self.memory_map.add_memory_region(
                self.m_name,
                self.module.ram,
                bytes(self.module.data),
                SegmentFlag.SegmentReadable | SegmentFlag.SegmentExecutable
            )
            # Add BSS
            if self.module.bss > 0:
                self.memory_map.add_memory_region(
                    "%s_BSS" % self.m_name,
                    self.module.ram + len(self.module.data),
                    None,
                    SegmentFlag.SegmentReadable | SegmentFlag.SegmentWritable,
                    0,
                    self.module.bss
                )
                self.add_user_section(
                    "BSS",
                    self.module.ram + len(self.module.data),
                    self.module.bss,
                    SectionSemantics.ReadWriteDataSectionSemantics
                )

        log_debug("NTRM %s load finished" % self.m_name)
        return True

    def perform_get_entry_point(self) -> int:
        if is_valid(getattr(self, "module", None)):
            return self.module.entry
        return -1

    def perform_get_address_size(self) -> int:
        return 4

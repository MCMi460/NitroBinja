# Binja
from binaryninja     import *
# NitroBinja
from ..nitro.nds     import NDS, NDSi
from ..nitro.header  import NDSHeader, NDSiHeader
from ..types         import is_valid, CPU
from .wrapper        import Wrapper

class NDSView(BinaryView):
    name = "NTR"
    long_name = "Nitro DS format (.nds)"

    @classmethod
    def is_valid_for_data(cls, data:binaryview.BinaryView) -> bool:
        return is_valid(NDSHeader(data.read(data.start, NDSHeader.size())))

    def __init__(self, bv:binaryview.BinaryView) -> None:
        super().__init__(parent_view=bv, file_metadata=bv.file)
        self.nds = None

    def init(self) -> bool:
        try:
            # Load the NDS(i) file
            container = NDS
            if is_valid(NDSiHeader(self.parent_view.read(0, NDSiHeader.size()))):
                container = NDSi
            log_debug("Attempting ROM load...")
            self.nds = container(self.parent_view.read(self.parent_view.start, self.parent_view.length))
            log_debug(f"Loaded ROM {self.nds.header.ROM_CODE} in {type(self.nds).__name__} mode")

            # Assign the BinaryView standards
            self.arch     = Architecture["armv7"]
            self.platform = self.arch.standalone_platform

            # Add spaces to memory map
            log_debug("Adding regions to memory map...")
            self.views = []
            with self.file.undoable_transaction():
                # ARM7/ARM9
                self.memory_map.add_memory_region(
                    "ARM7",
                    self.nds.header.ARM7_RAM,
                    bytes(self.nds.arm7.raw),
                    SegmentFlag.SegmentReadable | SegmentFlag.SegmentExecutable
                )
                self.memory_map.add_memory_region(
                    "ARM9",
                    self.nds.header.ARM9_RAM,
                    bytes(self.nds.arm9.raw),
                    SegmentFlag.SegmentReadable | SegmentFlag.SegmentExecutable
                )
                # Overlays
                for i, arm in enumerate((self.nds.arm7, self.nds.arm9)):
                    for idx, entry in enumerate(arm.overlay_table):
                        # Build wrapper object
                        wrapper = Wrapper(
                            arm.overlays[idx],
                            cpu     = CPU(i),
                            type    = Wrapper.Type.OVERLAY,
                            overlay = entry
                        )
                        assert is_valid(wrapper)
                        # Add region to memory map
                        raw  = BinaryView.new(wrapper.save())
                        view = BinaryViewType["OVL"].create(raw)
                        self.views.append((raw, view))
                        #assert view.read(entry.RAM_ADDRESS, 16) == arm.overlays[idx][:16]
        except Exception:
            log_error(traceback.format_exc())
            return False
        log_debug("ROM load finished")
        return True

    def perform_get_entry_point(self) -> int:
        if is_valid(self.nds):
            return self.nds.header.ARM9_ENTRY
        return -1

    def perform_is_executable(self) -> bool:
        return is_valid(self.nds)

    def perform_get_address_size(self) -> int:
        return 4

    def perform_get_default_endianness(self) -> Endianness:
        return Endianness.LittleEndian

class OverlayView(BinaryView):
    name = "OVL"
    long_name = "Nitro DS overlay format (.ntro)"

    @classmethod
    def is_valid_for_data(cls, data:binaryview.BinaryView) -> bool:
        return is_valid(Wrapper(data.read(data.start, data.length)))

    def __init__(self, bv:binaryview.BinaryView) -> None:
        super().__init__(parent_view=bv, file_metadata=bv.file)
        self.wrapper = None

    def init(self) -> bool:
        # Load the wrapper object
        self.wrapper = Wrapper(self.parent_view.read(self.parent_view.start, self.parent_view.length))
        assert is_valid(self.wrapper)
        self.name = f"{self.wrapper.cpu.name}:OVL_{int(self.wrapper.overlay.ID)}"
        log_debug(f"{self.name} loaded...")

        # Assign the BinaryView standards
        self.arch     = Architecture["armv7"]
        self.platform = self.arch.standalone_platform

        # Add to the memory map
        with self.file.undoable_transaction():
            self.memory_map.add_memory_region(
                self.name,
                self.wrapper.overlay.RAM_ADDRESS,
                self.wrapper.data,
                SegmentFlag.SegmentReadable | SegmentFlag.SegmentExecutable
            )

        return True

    def perform_get_entry_point(self) -> int:
        if is_valid(self.wrapper):
            return self.wrapper.overlay.RAM_ADDRESS
        return -1

    def perform_get_address_size(self) -> int:
        return 4

    def perform_get_default_endianness(self) -> Endianness:
        return Endianness.LittleEndian

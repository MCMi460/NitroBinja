# Binja
from binaryninja import *
# NitroBinja
from ntrbja.nds           import NDS, NDSi
from ntrbja.header        import NDSHeader, NDSiHeader
from ntrbja.types         import is_valid
from ntrbja.virtual_space import VirtualSpace

class NDSView(BinaryView):
    name = "NTR"
    long_name = "Nitro DS format (.nds)"

    @classmethod
    def is_valid_for_data(cls, data:binaryview.BinaryView) -> bool:
        return is_valid(NDSHeader(data.read(0, NDSHeader.size())))

    def __init__(self, bv:binaryview.BinaryView) -> None:
        super().__init__(parent_view=bv, file_metadata=bv.file)
        self.nds = None

    def init(self) -> None:
        try:
            # Load the NDS(i) file
            container = NDS
            if is_valid(NDSiHeader(self.parent_view.read(0, NDSiHeader.size()))):
                container = NDSi
            log_debug(f"Attempting ROM load...")
            self.nds = container(self.parent_view.read(self.parent_view.start, self.parent_view.length))
            log_debug(f"Loaded ROM {self.nds.header.ROM_CODE} in {type(self.nds).__name__} mode")

            # Assign the BinaryView standards
            self.arch     = Architecture["armv7"]
            self.platform = self.arch.standalone_platform

            # Clear virtual space if it already exists (e.g. Binja reloads the view)
            VirtualSpace.SPACES.clear()
            # Create the virtual spaces
            log_debug("Creating virtual spaces...")
            VirtualSpace( # ARM7
                real  = self.nds.header.ARM7_RAM,
                data  = self.nds.arm7.raw,
                flags = VirtualSpace.Executable,
                name  = "ARM7"
            )
            VirtualSpace( # ARM9
                real  = self.nds.header.ARM9_RAM,
                data  = self.nds.arm9.raw,
                flags = VirtualSpace.Executable,
                name  = "ARM9"
            )
            # Overlays
            for i, arm in enumerate((self.nds.arm7, self.nds.arm9)):
                for idx, entry in enumerate(arm.overlay_table):
                    VirtualSpace( # Overlay code
                        real  = entry.RAM_ADDRESS,
                        data  = arm.overlays[idx],
                        flags = VirtualSpace.Executable,
                        name  = f"OVL{7 + i * 2}_{int(entry.ID)}"
                    )
                    if entry.BSS_SIZE > 0:
                        VirtualSpace( # Overlay BSS
                            real  = entry.RAM_ADDRESS + len(arm.overlays[idx]),
                            data  = b"\x00" * entry.BSS_SIZE,
                            flags = VirtualSpace.Writable,
                            name  = f"OVL{7 + i * 2}_{int(entry.ID)}_BSS"
                        )

            # Add spaces to memory map
            log_debug("Adding regions to memory map...")
            with self.file.undoable_transaction():
                for space in VirtualSpace.SPACES:
                    # Convert flags
                    flags = SegmentFlag.SegmentReadable
                    if space.flags & VirtualSpace.Executable:
                        flags |= SegmentFlag.SegmentExecutable
                    if space.flags & VirtualSpace.Writable:
                        flags |= SegmentFlag.SegmentWritable
                    # Add region to memory map
                    self.memory_map.add_memory_region(
                        space.name,
                        space.start,
                        bytes(space.data),
                        flags
                    )
        except Exception:
            log_error(traceback.format_exc())
            return False
        log_debug("ROM load finished")
        return True

    def perform_get_entry_point(self) -> int:
        if is_valid(self.nds):
            entry = self.nds.header.ARM9_ENTRY
            space = VirtualSpace.search(entry)
            if space is not None:
                return space.to_virtual_address(entry)
        return -1

    def perform_is_executable(self) -> bool:
        return is_valid(self.nds)

    def perform_get_address_size(self) -> int:
        return 4

    def perform_get_default_endianness(self) -> Endianness:
        return Endianness.LittleEndian

NDSView.register()

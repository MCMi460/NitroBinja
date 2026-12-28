from ..types     import *
from .header     import NDSHeader
from .overlay    import OverlayEntry
from .algorithms import lz_reverse

class ARM:
    # LNH-team/pico-loader/common/moduleParams.h
    NITRO_MODULE_PARAMS_MAGIC:int    = 0xDEC00621
    TWILIGHT_MODULE_PARAMS_MAGIC:int = 0xDEC01463

    @struct
    class NitroModuleParams:
        AUTOLOAD_LIST_START: u32
        AUTOLOAD_LIST_END:   u32
        AUTOLOAD_START:      u32
        BSS_START:           u32
        BSS_END:             u32
        COMPRESSED_END:      u32
        SDK_VERSION:         u32
        LITTLE_MAGIC:        u32
        BIG_MAGIC:           u32

        def __validate__(self) -> bool:
            return all([
                self.AUTOLOAD_LIST_END >= self.AUTOLOAD_LIST_START,
                self.BSS_END           >= self.BSS_START
            ])

    @struct
    class TwilightModuleParams:
        AUTOLOAD_LIST_START: u32
        AUTOLOAD_LIST_END:   u32
        AUTOLOAD_START:      u32
        COMPRESSED_END:      u32
        LITTLE_MAGIC:        u32
        BIG_MAGIC:           u32

        def __validate__(self) -> bool:
            return all([
                self.AUTOLOAD_LIST_END >= self.AUTOLOAD_LIST_START
            ])

    # Virtual functions
    @staticmethod
    def fetch_overlay_bounds(header:NDSHeader) -> range:
        raise NotImplementedError("abstract virtual function")
    @staticmethod
    def fetch_module(header:NDSHeader, data:bytes) -> bytes:
        raise NotImplementedError("abstract virtual function")

    # TODO: Missing search for footer parameters?
    @staticmethod
    def scan_module_parameters(data:bytes, *, twl:bool = False) -> int:
        # Twilight/hybrid ROMs use a different module parameter magic
        if twl:
            params = ARM9.TwilightModuleParams
            magic  = ARM9.TWILIGHT_MODULE_PARAMS_MAGIC
        else:
            params = ARM9.NitroModuleParams
            magic  = ARM9.NITRO_MODULE_PARAMS_MAGIC
        # Little big magic exist side-by-side
        little_magic = magic.to_bytes(4, byteorder="little")
        big_magic    = magic.to_bytes(4, byteorder="big")
        # Search offset
        offset       = data.find(little_magic + big_magic)
        if offset == -1:
            return None
        return params(data[offset - params.offset("LITTLE_MAGIC"):])

    def __init__(self, parent:"NDS", data:bytes) -> None:
        # Parse the overlay table
        self.overlay_table:list[OverlayEntry] = list([
            OverlayEntry(data[i:i + OverlayEntry.size()])
            for i in self.fetch_overlay_bounds(parent.header)
        ])

        # Copy (& decompress) to overlays member
        self.overlays:list[bytes] = list([
            lz_reverse(parent[entry.FILE_ID])
            if entry.COMPRESSION_DETAILS.IS_COMPRESSED
            else parent[entry.FILE_ID]
            for entry in self.overlay_table
        ])

        # Trim to the main ARM module
        data = self.fetch_module(parent.header, data)

        # Parse module parameters
        self.params = self.scan_module_parameters(data)
        if self.params is not None:
            assert is_valid(self.params)

            if self.params.COMPRESSED_END != 0:
                # Attempt to decompress the binary
                data = lz_reverse(data)

        self.raw = data

    def __validate__(self) -> bool:
        return all([
            len(self.overlays[idx]) == entry.RAM_SIZE
            and entry.STATIC_INIT_START >= entry.RAM_ADDRESS
            and entry.STATIC_INIT_END <= entry.RAM_ADDRESS + len(self.overlays[idx]) + entry.BSS_SIZE
            for idx, entry in enumerate(self.overlay_table)
        ])

class ARM9(ARM):
    @staticmethod
    def fetch_overlay_bounds(header:NDSHeader) -> range:
        return range(
            header.ARM9_OVERLAY_OFFSET,
            header.ARM9_OVERLAY_OFFSET + header.ARM9_OVERLAY_SIZE,
            OverlayEntry.size()
        )
    @staticmethod
    def fetch_module(header:NDSHeader, data:bytes) -> bytes:
        return data[header.ARM9_OFFSET:header.ARM9_OFFSET + header.ARM9_SIZE]

class ARM7(ARM):
    @staticmethod
    def fetch_overlay_bounds(header:NDSHeader) -> range:
        return range(
            header.ARM7_OVERLAY_OFFSET,
            header.ARM7_OVERLAY_OFFSET + header.ARM7_OVERLAY_SIZE,
            OverlayEntry.size()
        )
    @staticmethod
    def fetch_module(header:NDSHeader, data:bytes) -> bytes:
        return data[header.ARM7_OFFSET:header.ARM7_OFFSET + header.ARM7_SIZE]

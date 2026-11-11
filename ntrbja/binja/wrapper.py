# Disclaimer: The Nitro wrapper format is a Nitro Binja invention, not a proprietary Nintendo format
from ..types         import *
from ..nitro.overlay import OverlayEntry

class Wrapper:
    WRAPPER_MAGIC:str = "NTRO" # NiTRo Overlay
    WRAPPER_VERSION:int = 1

    class Type(Enum):
        MAIN    = 0
        OVERLAY = 1

    @struct
    class Header:
        MAGIC:   Byte[4]
        VERSION: u16
        CPU:     u8
        TYPE:    u8
        OVERLAY: OverlayEntry

        def __parse__(self) -> None:
            try:
                self.MAGIC = bytes(self.MAGIC).decode("ASCII")
            except UnicodeDecodeError:
                self.MAGIC = None

        def __validate__(self) -> bool:
            return all([
                self.MAGIC == Wrapper.WRAPPER_MAGIC,
                (self.TYPE == Wrapper.Type.MAIN.value or is_valid(self.OVERLAY))
            ])

    def __init__(self, data:bytes, **kwargs) -> None:
        self._valid = False
        if len(data) >= self.Header.size() and is_valid(header := self.Header(data)):
            self.version = header.VERSION
            self.cpu     = CPU(header.CPU)
            self.type    = self.Type(header.TYPE)
            self.overlay = header.OVERLAY
            self.data    = data[len(header):]
            self._valid  = True
        elif len(kwargs) > 0:
            self.version = str(kwargs.get("version", self.WRAPPER_VERSION))
            self.cpu     = CPU(kwargs["cpu"])
            self.type    = self.Type(kwargs["type"])
            self.overlay = kwargs.get("overlay", OverlayEntry(bytearray(OverlayEntry.size())))
            self.data    = data
            self._valid  = True

    # Unoptimized, raw write-out of header and data
    def save(self) -> bytes:
        def to_bytes(val:int, size:int) -> bytes:
            return val.to_bytes(size, byteorder="little")
        buffer  = bytes()
        # Header.MAGIC ("NTRM", 4 bytes encoded ASCII string)
        buffer += self.WRAPPER_MAGIC.encode("ASCII")
        # Header.VERSION (u16)
        buffer += to_bytes(self.WRAPPER_VERSION, 2)
        # Header.CPU (u8)
        buffer += to_bytes(self.cpu.value, 1)
        # Header.TYPE (u8)
        buffer += to_bytes(self.type.value, 1)
        # Header.OVERLAY (OverlayEntry)
        buffer += to_bytes(self.overlay.ID, 4)
        buffer += to_bytes(self.overlay.RAM_ADDRESS, 4)
        buffer += to_bytes(self.overlay.RAM_SIZE, 4)
        buffer += to_bytes(self.overlay.BSS_SIZE, 4)
        buffer += to_bytes(self.overlay.STATIC_INIT_START, 4)
        buffer += to_bytes(self.overlay.STATIC_INIT_END, 4)
        buffer += to_bytes(self.overlay.FILE_ID, 4)
        buffer += to_bytes(int(self.overlay.COMPRESSION_DETAILS), 4)
        # Decompressed overlay data
        buffer += self.data
        return buffer

    def __validate__(self) -> bool:
        return self._valid

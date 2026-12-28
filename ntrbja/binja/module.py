# Disclaimer: The Nitro module format is a Nitro Binja invention, not a proprietary Nintendo format
from ..types         import *

class Module:
    MODULE_MAGIC:str = "NTRM" # NiTRo Module
    MODULE_VERSION:int = 1

    @struct
    class Header:
        MAGIC:       Byte[4]
        VERSION:     u16
        CPU:         u16
        ID:          u32
        RAM_ADDRESS: u32
        BSS_SIZE:    u32
        ENTRY_POINT: u32

        def __parse__(self) -> None:
            try:
                self.MAGIC = bytes(self.MAGIC).decode("ASCII")
            except UnicodeDecodeError:
                self.MAGIC = None

        def __validate__(self) -> bool:
            return all([
                self.MAGIC == Module.MODULE_MAGIC
            ])

    def __init__(self, data:bytes, **kwargs) -> None:
        self._valid = False
        if len(data) >= self.Header.size() and is_valid(header := self.Header(data)):
            self.version = header.VERSION
            self.cpu     = CPU(header.CPU)
            self.id      = header.ID
            self.ram     = header.RAM_ADDRESS
            self.bss     = header.BSS_SIZE
            self.entry   = header.ENTRY_POINT
            self.data    = data[len(header):]
            self._valid  = True
        elif len(kwargs) > 0:
            self.version = str(kwargs.get("version", self.MODULE_VERSION))
            self.cpu     = CPU(kwargs["cpu"])
            self.id      = int(kwargs.get("id", 0xFFFFFFFF))
            self.ram     = int(kwargs.get("ram", 0))
            self.bss     = int(kwargs.get("bss", 0))
            self.entry   = int(kwargs.get("entry", 0))
            self.data    = data
            self._valid  = True

    # Unoptimized, raw write-out of header and data
    def save(self) -> bytes:
        def to_bytes(val:int, size:int) -> bytes:
            return val.to_bytes(size, byteorder="little")
        buffer  = bytes()
        # Header.MAGIC ("NTRM", 4 bytes encoded ASCII string)
        buffer += self.MODULE_MAGIC.encode("ASCII")
        # Header.VERSION (u16)
        buffer += to_bytes(self.MODULE_VERSION, 2)
        # Header.CPU (u16)
        buffer += to_bytes(self.cpu.value, 2)
        # Header.ID (u32)
        buffer += to_bytes(self.id, 4)
        # Header.RAM_ADDRESS (u16)
        buffer += to_bytes(self.ram, 4)
        # Header.BSS_SIZE (u16)
        buffer += to_bytes(self.bss, 4)
        # Header.ENTRY_POINT (u16)
        buffer += to_bytes(self.entry, 4)
        # Decompressed module data
        buffer += self.data
        return buffer

    def __validate__(self) -> bool:
        return self._valid

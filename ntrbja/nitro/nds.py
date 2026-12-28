from ..types  import *
from .header  import *
from .narc    import *
from .arm     import *
from .overlay import *

class NDS:
    SYSCODE = "NTR"
    @classmethod
    def parse_header(cls, data:bytes) -> NDSHeader:
        return NDSHeader(data)

    def __init__(self, data:bytes) -> None:
        self.raw = data

        # Parse and validate the header
        self.header = self.parse_header(data)
        assert is_valid(self.header)

        # Parse the file system
        self.fnt = FNT(data[self.header.FNT_OFFSET:self.header.FNT_OFFSET + self.header.FNT_SIZE])
        self.fat = FAT(data[self.header.FAT_OFFSET:self.header.FAT_OFFSET + self.header.FAT_SIZE])
        assert is_valid(self.fnt) and is_valid(self.fat)

        # Parse and read the ARM9/7
        self.arm9 = ARM9(self, data)
        self.arm7 = ARM7(self, data)
        assert is_valid(self.arm9) and is_valid(self.arm7)

    def __getitem__(self, key:str | int) -> bytes:
        if isinstance(key, str):
            key = self.fnt[key]
        assert isinstance(key, int)
        assert key < len(self.fat)
        fat_entry = self.fat[key]
        return self.raw[fat_entry.START_ADDRESS:fat_entry.END_ADDRESS]

class NDSi(NDS):
    SYSCODE = "TWL"
    @staticmethod
    def parse_header(data:bytes) -> NDSiHeader:
        return NDSiHeader(data)

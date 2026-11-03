from .types   import *
from .header  import *
from .narc    import *
from .overlay import *

class NDS:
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

        # Parse the overlay table
        self.overlay_table:list[OverlayEntry] = list([
            OverlayEntry(data[i:i + OverlayEntry.size()])
            for i in range(
                self.header.ARM9_OVERLAY_OFFSET,
                self.header.ARM9_OVERLAY_OFFSET + self.header.ARM9_OVERLAY_SIZE,
                OverlayEntry.size()
            )
        ])

        # Copy to convenient overlays member
        self.overlays:list[bytes] = list([
            self[entry.FILE_ID]
            for entry in self.overlay_table
        ])

    def __getitem__(self, key:str | int) -> bytes:
        if isinstance(key, str):
            key = self.fnt[key]
        assert isinstance(key, int)
        assert key < len(self.fat)
        fat_entry = self.fat[key]
        return self.raw[fat_entry.START_ADDRESS:fat_entry.END_ADDRESS]

class NDSi(NDS):
    @staticmethod
    def parse_header(data:bytes) -> NDSiHeader:
        return NDSiHeader(data)

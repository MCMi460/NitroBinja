from ..types import *

# https://problemkaputt.de/gbatek-ds-cartridge-nitrorom-and-nitroarc-file-systems.htm
@struct
class OverlayEntry:
    ID:                  u32
    RAM_ADDRESS:         u32
    RAM_SIZE:            u32
    BSS_SIZE:            u32
    STATIC_INIT_START:   u32
    STATIC_INIT_END:     u32
    FILE_ID:             u32
    COMPRESSION_DETAILS: DoubleWord

    # TODO: Information about CompressionDetails
    # Seems to change between games?
    # https://reverseengineering.wiki/index.php/Fact:Nintendo_DS_ROM_image_(NDS)/struct/Overlay_table_entry_(ndspy_view)
    @bitfield
    class CompressionDetails:
        COMPRESSED_SIZE: u32 = 24
        IS_COMPRESSED        = 1
        SIGNED               = 1
        RESERVED             = 6

    def __parse__(self) -> None:
        self.COMPRESSION_DETAILS = self.CompressionDetails(self.COMPRESSION_DETAILS)

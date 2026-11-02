from .types import *
from .algorithms import crc16

# https://problemkaputt.de/gbatek-ds-cartridge-header.htm
@struct
class NDSHeader:
    # Game meta
    TITLE:                  Byte[12]
    ROM_CODE:               Byte[4]
    MAKER_CODE:             Byte[2]
    UNIT_CODE:              Byte
    ENCRYPTION_SEED_SELECT: Byte
    DEVICE_CAPACITY:        Byte
    RESERVED_15:            Byte[7]
    RESERVED_1C:            Byte
    NDS_REGION:             Byte
    ROM_VERSION:            Byte
    AUTOSTART:              Byte

    # ARM9
    ARM9_OFFSET: DoubleWord
    ARM9_ENTRY:  DoubleWord
    ARM9_RAM:    DoubleWord
    ARM9_SIZE:   DoubleWord

    # ARM7
    ARM7_OFFSET: DoubleWord
    ARM7_ENTRY:  DoubleWord
    ARM7_RAM:    DoubleWord
    ARM7_SIZE:   DoubleWord

    # File Name Table (FNT)
    FNT_OFFSET: DoubleWord
    FNT_SIZE:   DoubleWord

    # File Allocation Table (FAT)
    FAT_OFFSET: DoubleWord
    FAT_SIZE:   DoubleWord

    # ARM9 & ARM7 overlay
    ARM9_OVERLAY_OFFSET: DoubleWord
    ARM9_OVERLAY_SIZE:   DoubleWord
    ARM7_OVERLAY_OFFSET: DoubleWord
    ARM7_OVERLAY_SIZE:   DoubleWord

    # Port settings
    PORT_SETTING_NORMAL: DoubleWord
    PORT_SETTING_KEY1:   DoubleWord

    ICON_TITLE_OFFSET: DoubleWord
    SECURE_AREA_CSUM:  Word
    SECURE_AREA_DELAY: Word

    # Addresses of ARM9 & ARM7 autoload hook lists
    # TODO: Review
    ARM9_AUTOLOAD_HOOK_LIST: DoubleWord
    ARM7_AUTOLOAD_HOOK_LIST: DoubleWord

    SECURE_AREA_DISABLE: DoubleWord[2]
    TOTAL_USED_ROM_SIZE: DoubleWord
    ROM_HEADER_SIZE:     DoubleWord
    UNKNOWN_88:          DoubleWord
    RESERVED_8C:         Byte[8]

    NAND_ROM_END:  Word
    NAND_RW_START: Word

    RESERVED_98: Byte[0x18]
    RESERVED_B0: Byte[0x10]

    # Nintendo logo
    NINTENDO_LOGO:      Byte[0x9C]
    NINTENDO_LOGO_CSUM: Word

    # Header checksum (CRC-16)
    HEADER_CSUM: Word

    # Debug
    DEBUG_ROM_OFFSET:  DoubleWord
    DEBUG_SIZE:        DoubleWord
    DEBUG_RAM_ADDRESS: DoubleWord

    RESERVED_16C: Byte[4]
    RESERVED_170: Byte[0x90]
    RESERVED_200: Byte[0xE00]

    # Bitfield types
    @bitfield
    class Autostart: # TODO: Review
        PADDING = 2
        SKIP_HS_INPUT = 1

    def __parse__(self) -> None:
        # Decode strings
        self.TITLE      = bytes(self.TITLE).decode("ASCII")
        self.ROM_CODE   = bytes(self.ROM_CODE).decode("ASCII")
        self.MAKER_CODE = bytes(self.MAKER_CODE).decode("ASCII")

        # Apply bitfields
        self.AUTOSTART = self.Autostart(self.AUTOSTART)

    def __validate__(self) -> bool:
        return all([
            len(self.raw) == 0x1000,
            int(self.NINTENDO_LOGO_CSUM) == crc16(bytes(self.NINTENDO_LOGO)),
            int(self.HEADER_CSUM) == crc16(self.raw[:0x15E]),
        ])

# https://problemkaputt.de/gbatek-dsi-cartridge-header.htm
class NDSiHeader(NDSHeader):
    # TODO: Additional DSi fields...

    @bitfield
    class Flags:
        HAS_TWL_EXCLUSIVE_REGION = 1
        MODCRYPTED               = 1
        MODCRYPT_KEY_SELECT      = 1
        DISABLE_DEBUG            = 1

    @bitfield
    class PermitJump:
        JUMP     = 1
        TMP_JUMP = 1

    def __parse__(self) -> None:
        # Parse the NDSHeader first
        super().__parse__()

        # Define DSi-specific members
        self.ARM9_PARAMETERS_OFFSET = self.UNKNOWN_88
        self.ARM7_PARAMETERS_OFFSET = self.RESERVED_8C[:4]
        self.NTR_ROM_REGION_END     = self.RESERVED_8C[4:6]
        self.TWL_ROM_REGION_START   = self.RESERVED_8C[6:]

        # Apply bitfields
        self.FLAGS       = self.Flags(self.RESERVED_1C)
        self.PERMIT_JUMP = self.PermitJump(self.NDS_REGION)

        # Remove unused members
        del self.RESERVED_1C
        del self.NDS_REGION
        del self.UNKNOWN_88
        del self.RESERVED_8C

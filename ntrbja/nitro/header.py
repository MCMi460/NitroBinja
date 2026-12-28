from ..types     import *
from .algorithms import crc16

# https://problemkaputt.de/gbatek-ds-cartridge-header.htm
@struct
class NDSHeader:
    # Game meta
    TITLE:                  Byte[12]
    ROM_CODE:               Byte[4]
    MAKER_CODE:             Byte[2]
    UNIT_CODE:              u8
    ENCRYPTION_SEED_SELECT: Byte
    DEVICE_CAPACITY:        Byte
    RESERVED_15:            Byte[7]
    RESERVED_1C:            Byte
    NDS_REGION:             Byte
    ROM_VERSION:            Byte
    AUTOSTART:              Byte

    # ARM9
    ARM9_OFFSET: u32
    ARM9_ENTRY:  u32
    ARM9_RAM:    u32
    ARM9_SIZE:   u32

    # ARM7
    ARM7_OFFSET: u32
    ARM7_ENTRY:  u32
    ARM7_RAM:    u32
    ARM7_SIZE:   u32

    # File Name Table (FNT)
    FNT_OFFSET: u32
    FNT_SIZE:   u32

    # File Allocation Table (FAT)
    FAT_OFFSET: u32
    FAT_SIZE:   u32

    # ARM9 & ARM7 overlay tables
    ARM9_OVERLAY_OFFSET: u32
    ARM9_OVERLAY_SIZE:   u32
    ARM7_OVERLAY_OFFSET: u32
    ARM7_OVERLAY_SIZE:   u32

    # Port settings
    PORT_SETTING_NORMAL: DoubleWord
    PORT_SETTING_KEY1:   DoubleWord

    ICON_TITLE_OFFSET: u32
    SECURE_AREA_CSUM:  Word
    SECURE_AREA_DELAY: Word

    # Addresses of ARM9 & ARM7 autoload hook lists
    # TODO: Review
    ARM9_AUTOLOAD_HOOK_LIST: u32
    ARM7_AUTOLOAD_HOOK_LIST: u32

    SECURE_AREA_DISABLE: DoubleWord[2]
    TOTAL_USED_ROM_SIZE: u32
    ROM_HEADER_SIZE:     u32
    UNKNOWN_88:          DoubleWord
    RESERVED_8C:         Byte[8]

    NAND_ROM_END:  Word
    NAND_RW_START: Word

    RESERVED_98: Byte[0x18]
    RESERVED_B0: Byte[0x10]

    # Nintendo logo
    NINTENDO_LOGO:      Byte[0x9C]
    NINTENDO_LOGO_CSUM: u16

    # Header checksum (CRC-16)
    HEADER_CSUM: u16

    # Debug
    DEBUG_ROM_OFFSET:  u32
    DEBUG_SIZE:        u32
    DEBUG_RAM_ADDRESS: u32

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
            self.NINTENDO_LOGO_CSUM == crc16(bytes(self.NINTENDO_LOGO)),
            self.HEADER_CSUM == crc16(self.raw[:0x15E]),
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
    
    def __validate__(self) -> bool:
        return super().__validate__() and all([
            self.UNIT_CODE & 2,
        ])

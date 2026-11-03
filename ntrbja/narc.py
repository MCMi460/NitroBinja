# https://problemkaputt.de/gbatek-ds-cartridge-nitrorom-and-nitroarc-file-systems.htm
from .types import *

@struct
class NARCHeader:
    MAGIC:       Byte[4]
    BYTE_ORDER:  u16
    VERSION:     u16
    FILE_SIZE:   u32
    CHUNK_SIZE:  u16
    CHUNK_COUNT: u16
    FAT_NAME:    Byte[4]
    FAT_SIZE:    u32
    FILE_COUNT:  u16
    RESERVED_1A: Byte[2]

    def __parse__(self) -> None:
        self.MAGIC = bytes(self.MAGIC).decode("ASCII")

    def __validate__(self) -> bool:
        return all([
            self.MAGIC == "NARC"
        ])

@struct
class FATHeader:
    MAGIC:      Byte[4]
    CHUNK_SIZE: u32
    FILE_COUNT: u16
    RESERVED_A: Byte[2]

    def __parse__(self) -> None:
        self.MAGIC = bytes(self.MAGIC).decode("ASCII")

    def __validate__(self) -> bool:
        return all([
            self.MAGIC == "BTAF"
        ])

class NARC:
    def __init__(self, data:bytes) -> None:
        pass

class FNT:
    @struct
    class Table:
        SUBTABLE_OFFSET:   u32
        SUBTABLE_FIRST_ID: u16
        RESERVED_UNION:    u16

        def __parse__(self) -> None:
            if self.RESERVED_UNION >= 0xF000:
                self.PARENT_ID       = self.RESERVED_UNION
            elif self.RESERVED_UNION <= 4096:
                self.DIRECTORY_COUNT = self.RESERVED_UNION
            del self.RESERVED_UNION

        def __validate__(self) -> bool:
            return all([
                hasattr(self, "PARENT_ID") or hasattr(self, "DIRECTORY_COUNT")
            ])

    class Subtable:
        def __init__(self, data:bytes) -> None:
            self.TYPE_LENGTH = u8(data[:1])

            # Private members
            self.__is_valid = True

            # Public members
            self.is_end    = False
            self.is_subdir = False

            if self.TYPE_LENGTH == 0x80:
                self.__is_valid = False
            elif self.TYPE_LENGTH == 0:
                self.is_end = True
            else:
                if self.TYPE_LENGTH < 0x80:
                    self.length = self.TYPE_LENGTH
                else:
                    self.length    = self.TYPE_LENGTH - 0x80
                    self.is_subdir = True

            self.NAME = data[1:self.length + 1].decode("ASCII")
            if self.is_subdir:
                self.SUB_DIRECTORY_ID = u8(data[self.length + 1:self.length + 2])

        def __validate__(self) -> bool:
            return self.__is_valid

    def __init__(self, data:bytes) -> None:
        # Read first FNT main table entry, assert that it is valid
        self.main_table:list[self.Table] = [ self.Table(data) ]
        assert is_valid(self.main_table[0]) and hasattr(self.main_table[0], "DIRECTORY_COUNT")

        # Read subsequent main table entries, assert validity on each
        for i in range(1, self.main_table[0].DIRECTORY_COUNT):
            table = self.Table(data[i * 8:])
            assert is_valid(table)
            self.main_table.append(table)

        # Read sub table entries, assert validity
        self.sub_tables:list[self.Subtable] = []
        for table in self.main_table:
            subtable = self.Subtable(data[table.SUBTABLE_OFFSET:])
            assert is_valid(subtable)
            if subtable.is_subdir:
                subtable.main_table = self.main_table[subtable.SUB_DIRECTORY_ID]
            self.sub_tables.append(subtable)

    def __getitem__(self, path:str) -> int:
        # TODO: Smoothen FNT/FAT implementation
        raise NotImplementedError()

class FAT:
    @struct
    class Entry:
        START_ADDRESS: u32
        END_ADDRESS:   u32

        def __parse__(self) -> None:
            self.SIZE = self.END_ADDRESS - self.START_ADDRESS

        def __validate__(self) -> bool:
            return all([
                self.END_ADDRESS >= self.START_ADDRESS,
            ])

    def __init__(self, data:bytes) -> None:
        self.table:list[self.Entry] = []
        while len(data) != 0:
            self.table.append(self.Entry(data))
            data = data[self.Entry.size():] # Slice/increment

    def __getitem__(self, index:int) -> 'FAT.Entry':
        # Slices not supported at the moment, must be int
        assert isinstance(index, int)
        return self.table[index]

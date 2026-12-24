# https://problemkaputt.de/gbatek-ds-cartridge-nitrorom-and-nitroarc-file-systems.htm
from ..types import *

class NARC:
    @struct
    class Header:
        MAGIC:       Byte[4]
        BYTE_ORDER:  u16
        VERSION:     u16
        FILE_SIZE:   u32
        SIZE:        u16
        CHUNK_COUNT: u16

        def __parse__(self) -> None:
            self.MAGIC = bytes(self.MAGIC).decode("ASCII")

        def __validate__(self) -> bool:
            return all([
                self.MAGIC       == "NARC",
                self.SIZE        == len(self),
                self.CHUNK_COUNT == 3
            ])

    def __init__(self, data:bytes) -> None:
        # Cursor for traversing data
        cursor = 0

        self.header = self.Header(data)
        assert is_valid(self.header)
        cursor += len(self.header)

        self.fat_header = FAT.Header(data[cursor:])
        assert is_valid(self.fat_header)
        cursor += len(self.fat_header)

        self.fat = FAT(data[cursor:cursor + self.fat_header.FILE_COUNT * FAT.Entry.size()])
        assert is_valid(self.fat)
        cursor += len(self.fat) * FAT.Entry.size()

        self.fnt_header = FNT.Header(data[cursor:])
        assert is_valid(self.fnt_header)
        cursor += len(self.fnt_header)

        self.fnt = FNT(data[cursor:cursor + self.fnt_header.SIZE])
        assert is_valid(self.fnt) # Unimplemented, always TRUE - assertion error otherwise
        cursor += self.fnt_header.SIZE - len(self.fnt_header)

        cursor = (cursor + 3) & ~3 # Pad to 4-byte alignment

        self.fimg_header = FIMG.Header(data[cursor:])
        assert is_valid(self.fimg_header)

        self.image_block = data[cursor + len(self.fimg_header):cursor + self.fimg_header.SIZE]

    def __getitem__(self, index:int) -> bytes:
        # Must be of type int
        assert isinstance(index, int)
        entry = self.fat[index]
        return self.image_block[entry.START_ADDRESS:entry.END_ADDRESS]

    def __len__(self) -> int:
        return self.fat_header.FILE_COUNT

class FAT:
    @struct
    class Header:
        MAGIC:      Byte[4]
        SIZE:       u32
        FILE_COUNT: u16
        RESERVED_A: Byte[2]

        def __parse__(self) -> None:
            self.MAGIC = bytes(self.MAGIC).decode("ASCII")

        def __validate__(self) -> bool:
            return all([
                self.MAGIC == "BTAF"
            ])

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
        # Read all bytes into FAT.Entrys
        self.table:list[self.Entry] = []
        while len(data) > 0:
            # Assert validity of each entry
            entry = self.Entry(data)
            assert is_valid(entry)
            # Append to FAT table
            self.table.append(entry)
            data = data[len(entry):] # Slice/increment

    def __len__(self) -> int:
        return len(self.table)

    def __getitem__(self, index:int) -> 'FAT.Entry':
        # Slices not supported at the moment, must be int
        assert isinstance(index, int)
        return self.table[index]

    def __validate__(self) -> bool:
        return all([ is_valid(entry) for entry in self.table ])

class FNT:
    @struct
    class Header:
        MAGIC: Byte[4]
        SIZE:  u32

        def __parse__(self) -> None:
            self.MAGIC = bytes(self.MAGIC).decode("ASCII")

        def __validate__(self) -> bool:
            return all([
                self.MAGIC == "BTNF"
            ])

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
                    self.SUB_DIRECTORY_ID = u16(data[self.length + 1:self.length + 3]) & 0xFFF

        def __len__(self) -> int:
            return 1 + self.length + (2 if self.is_subdir else 0)

        def __validate__(self) -> bool:
            return self.__is_valid

    def _recurse(self, index:int, path:str = ""):
        table = self.Table(self.raw[index * self.Table.size():])
        assert is_valid(table)

        index = int(table.SUBTABLE_OFFSET)
        file  = int(table.SUBTABLE_FIRST_ID)
        while True:
            sub_table = self.Subtable(self.raw[index:])
            assert is_valid(sub_table)
            if sub_table.is_end:
                break
            index += len(sub_table)

            next_path = "%s/%s" % (path, sub_table.NAME)
            self.tree[path].append(sub_table.NAME)
            if sub_table.is_subdir:
                self.tree[next_path] = []
                self._recurse(sub_table.SUB_DIRECTORY_ID, next_path)
            else:
                self.tree[next_path] = file
            file += 1

    def __init__(self, data:bytes) -> None:
        self.raw  = data
        self.tree = {}

        # Root node
        self.tree[""] = []
        # Recursively parse the file tree
        self._recurse(0)

    def keys(self) -> list[str]:
        return self.tree.keys()

    def __getitem__(self, path:str) -> 'FNT.Subtable':
        assert isinstance(path, str)
        return self.tree[path]

class FIMG: # Just a namespace to conform to standard
    @struct
    class Header:
        MAGIC: Byte[4]
        SIZE:  u32

        def __parse__(self) -> None:
            self.MAGIC = bytes(self.MAGIC).decode("ASCII")

        def __validate__(self) -> bool:
            return all([
                self.MAGIC == "GMIF"
            ])

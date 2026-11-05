# Encapsulation for virtual addressing.
# Intended for supporting Binary Ninja's memory mapping.

def align_4(address:int) -> int:
    return (address + 3) & ~3

class VirtualSpace:
    # Static members
    DEFAULT_BASE:int = 0x10000000
    SPACES:list['VirtualSpace'] = []

    # Weak bitmask implementation
    Executable:int = 1
    Writable:int   = 2

    @classmethod
    def search(cls, address:int) -> 'VirtualSpace | None':
        for space in cls.SPACES:
            if space.is_real_address(address):
                return space
        return None

    def __init__(self, *, real:int, data:bytes, flags:int = 0, extra:int = 0, name:str = "") -> None:
        # Determine virtual address based on existing space occupation
        start = self.DEFAULT_BASE
        if len(self.SPACES) > 0:
            start = self.SPACES[-1].end

        # Initialize member constants
        self.start = align_4(start)
        self.end   = align_4(start + len(data) + extra)
        self.real  = real
        self.data  = data
        self.extra = extra
        self.flags = flags
        self.name  = name

        # Append new space object to the global virtual space
        self.SPACES.append(self)

    # Accepts real addresses
    def is_real_address(self, address:int) -> bool:
        return 0 <= (address - self.real) < (self.end - self.start)

    # Accepts virtual addresses
    def is_virtual_address(self, address:int) -> bool:
        return self.start <= address < self.end

    def to_virtual_address(self, address:int) -> int:
        assert self.is_real_address(address)
        return address - self.real + self.start

    def to_real_address(self, address:int) -> int:
        assert self.is_virtual_address(address)
        return address - self.start + self.real

    # Accepts real addresses ONLY - convert BEFORE indexing
    # Virtual address space MAY overlap with real address space,
    # making automatic detecting impossible in edge-case scenarios.
    def __getitem__(self, index:int | slice) -> bytes:
        assert isinstance(index, int) or isinstance(index, slice)
        return self.data[index]

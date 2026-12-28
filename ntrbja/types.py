import struct as strct

# For pre-3.15:
import sys
if sys.version_info < (3, 15):
    class frozendict(dict):
        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs)

        def __mutate_fail(self) -> None:
            raise TypeError(f"'{type(self)}' object does not support item assignment")

        # Override some of the standard dict mutation operators
        def __setitem__(self, *args, **kwargs) -> None:
            self.__mutate_fail()
        def __delitem__(self, *args, **kwargs) -> None:
            self.__mutate_fail()
        def update(self, *args, **kwargs) -> None:
            self.__mutate_fail()
        def clear(self, *args, **kwargs) -> None:
            self.__mutate_fail()

# Meta
def struct(cls):
    members = cls.__annotations__

    # Identifier
    cls.__is_struct = True

    def __init__(self, data:bytes) -> None:
        # Conform non-bytes objects
        if not isinstance(data, bytes):
            data = bytes(data)
        self.raw = data[:len(self)]

        cur = 0 # Seek from pos 0
        self._fields:list[str] = []
        parse = True

        for member, mem_cls in members.items():
            try:
                if isinstance(mem_cls, Array):
                    attr = Array(type=mem_cls.type, length=mem_cls.length)
                    cls = mem_cls.type
                    for idx in range(len(mem_cls)):
                        attr[idx] = cls(data[cur:cur + cls.SIZE])
                        cur += cls.SIZE
                elif is_struct(mem_cls):
                    attr = mem_cls(data[cur:])
                    cur += len(attr)
                elif issubclass(mem_cls, Primitive):
                    attr = mem_cls(data[cur:cur + mem_cls.SIZE])
                    cur += attr.SIZE
                else:
                    raise TypeError("members of a struct must be one of types:\n"
                    + "Array, @struct, Primitive")
            except AssertionError:
                # Do not attempt to parse
                parse = False
                break

            setattr(self, member, attr)
            self._fields.append(member)

        # Call parser, if it exists
        parser = getattr(self, "__parse__", None)
        if parse and callable(parser):
            try:
                parser()
            except:
                setattr(self, "__is_invalid", True)

    def __len__(self) -> int:
        return size()

    def __repr__(self) -> str:
        fields = []
        for field in members:
            try:
                fields.append(f"{field}={getattr(self, field)}")
            except AttributeError:
                continue
        fields = ", ".join(fields)
        return f"{cls.__name__}({fields})"

    def __bytes__(self) -> bytes:
        return b""

    def size() -> int:
        return cls.offset("")

    def offset(field:str) -> int:
        cur = 0
        for member, mem_cls in members.items():
            if member == field:
                return cur
            elif isinstance(mem_cls, Array):
                cur += mem_cls.type.SIZE * len(mem_cls)
            elif is_struct(mem_cls):
                cur += mem_cls.size()
            elif issubclass(mem_cls, Primitive):
                cur += mem_cls.SIZE
        return cur

    # Set @struct standards
    cls.__init__  = __init__
    cls.__len__   = __len__
    cls.__repr__  = __repr__
    cls.__bytes__ = __bytes__
    cls.size      = size
    cls.offset    = offset

    # Create members property (note: not a mutable property)
    def members_getter(self) -> frozendict:
        return frozendict({ field: getattr(self, field) for field in self._fields })
    setattr(cls, "members", property(members_getter))

    return cls

def bitfield(cls):
    members = { var: getattr(cls, var) for var in vars(cls) if not var.startswith("__") }
    types   = cls.__annotations__

    def __init__(self, data:bytes, *, byteorder:str = "little") -> None:
        # Conform non-bytes objects
        if not isinstance(data, bytes):
            data = bytes(data)

        # Set members
        self.byteorder = byteorder

        # Iterate through bitfield
        cur = 0 # Seek from pos 0 (cur is in bits)
        self._fields:list[str] = []
        data_int = int.from_bytes(data, byteorder=self.byteorder)
        for member, count in members.items():
            # Bitmask to fetch arbitrary length field
            mask = (1 << count) - 1
            val  = (data_int >> cur) & mask

            # Conform to typing if annotated
            if types.get(member) is not None:
                # Only accept primitive retyping
                assert issubclass(types[member], Primitive)
                val = types[member](val.to_bytes(4, byteorder=self.byteorder))

            setattr(self, member, val)
            self._fields.append(member)

            # Increment cursor
            cur += count

    # Aligns to nearest byte
    def __len__(self) -> int: # How to handle custom alignment?
        return (sum(members.values()) + 7) // 8

    # zfills to the member size unless otherwise annotated
    def __repr__(self) -> str:
        fields = []
        for field in members:
            attr = getattr(self, field)
            if types.get(field) is not None and isinstance(attr, Primitive):
                fields.append(f"{field}={attr!r}")
            else:
                fields.append(f"{field}={attr:0{members[field]}b}")
        fields = ", ".join(fields)

        return f"{cls.__name__}({fields})"

    def __bytes__(self) -> bytes:
        pos = data_int = 0
        for field in members:
            data_int += getattr(self, field) << pos
            pos      += members[field]
        return data_int.to_bytes(len(self), byteorder=self.byteorder)

    def __int__(self) -> int:
        return int.from_bytes(bytes(self), byteorder=self.byteorder)

    # Set @bitfield standards
    cls.__init__   = __init__
    cls.__len__    = __len__
    cls.__repr__   = __repr__
    cls.__bytes__  = __bytes__
    cls.__int__    = __int__

    # Create fields property (note: not a mutable property)
    def fields_getter(self) -> frozendict:
        return frozendict({ field: getattr(self, field) for field in self._fields })
    setattr(cls, "fields", property(fields_getter))

    return cls

class classproperty:
    def __init__(self, get:callable) -> None:
        self.get = get

    def __get__(self, _, owner:type = None):
        assert owner is not None
        return self.get(owner)

def is_valid(obj:object) -> bool:
    if obj is None:
        return False

    validity_override = bool(getattr(obj, "__is_invalid", False))
    if validity_override:
        return False

    validate = getattr(obj, "__validate__", None)
    if callable(validate):
        try:
            return bool(validate())
        except AttributeError:
            return False

    return True

def is_struct(obj:object) -> bool:
    if obj is None:
        return False
    return bool(getattr(obj, "__is_struct", False))

# Most primitive level types
class Primitive:
    SIZE:int = 0

    @classmethod
    def __class_getitem__(cls, size:int) -> "Array":
        return Array(type=cls, length=size)

    def __init__(self, data:bytes, *, byteorder:str = "little") -> None:
        assert len(data) == len(self)
        self.data = data
        self.byteorder = byteorder

    def __len__(self) -> int:
        return type(self).SIZE

    def __bytes__(self) -> bytes:
        return self.data

    def __int__(self) -> int:
        return int.from_bytes(bytes(self), byteorder=self.byteorder)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self})"

    def __str__(self) -> str:
        try:
            return f"0x{self:X}"
        except TypeError:
            return str(self.data)

class Array(list): # TODO: Use immutable tuples
    def __init__(self, *args, type:Primitive, length:int, **kwargs) -> None:
        super().__init__(*args, **kwargs)

        # Pad array
        while super().__len__() < length:
            self.append(None)
        assert super().__len__() == length

        # Store type data
        self.type = type
        self.length = length

    def __len__(self) -> int:
        return self.length

    def __getitem__(self, index:int | slice) -> "Array":
        if isinstance(index, slice):
            section = super().__getitem__(index)
            return Array(section, type=self.type, length=len(section))
        return super().__getitem__(index)

    def __bytes__(self) -> bytes:
        data = bytes()
        for obj in self:
            data += bytes(obj)
        return data

class Byte(Primitive):
    SIZE:int = 1

class Word(Primitive):
    SIZE:int = 2

class DoubleWord(Primitive):
    SIZE:int = 4

# Convenient type wrappers
class u8(Byte, int):
    def __new__(cls, data:bytes, *args, **kwargs) -> "u8":
        return int.__new__(cls, int(strct.unpack("<B", data)[0]), *args, **kwargs)
class s8(Byte, int):
    def __new__(cls, data:bytes, *args, **kwargs) -> "s8":
        return int.__new__(cls, int(strct.unpack("<b", data)[0]), *args, **kwargs)

class u16(Word, int):
    def __new__(cls, data:bytes, *args, **kwargs) -> "u16":
        return int.__new__(cls, int(strct.unpack("<H", data)[0]), *args, **kwargs)
class s16(Word, int):
    def __new__(cls, data:bytes, *args, **kwargs) -> "s16":
        return int.__new__(cls, int(strct.unpack("<h", data)[0]), *args, **kwargs)

class u32(DoubleWord, int):
    def __new__(cls, data:bytes, *args, **kwargs) -> "u32":
        return int.__new__(cls, int(strct.unpack("<I", data)[0]), *args, **kwargs)
class s32(DoubleWord, int):
    def __new__(cls, data:bytes, *args, **kwargs) -> "s32":
        return int.__new__(cls, int(strct.unpack("<i", data)[0]), *args, **kwargs)

# Enums
from enum import Enum

class CPU(Enum):
    ARM7 = 0
    ARM9 = 1

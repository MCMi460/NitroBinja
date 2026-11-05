from ..types import *

# https://problemkaputt.de/gbatek-bios-misc-functions.htm
def crc16(data:bytes) -> int:
    val = ( 0xC0C1, 0xC181, 0xC301, 0xC601, 0xCC01, 0xD801, 0xF001, 0xA001 )
    crc = 0xFFFF
    for i in range(len(data)):
        crc ^= data[i]
        for j in range(8):
            carry = crc & 1
            crc >>= 1
            if carry:
                crc ^= (val[j] << (7 - j))
        crc &= 0xFFFF
    return crc

# https://problemkaputt.de/gbatek-lz-decompression-functions.htm
# https://problemkaputt.de/gbatek-dsi-sd-mmc-firmware-font-file.htm
def lz_reverse(data:bytes) -> bytes:
    @struct
    class Footer:
        COMPRESSED_SIZE: Byte[3]
        FOOTER_SIZE:     u8
        EXTRA_DEST_SIZE: u32

        def __parse__(self) -> None:
            self.COMPRESSED_SIZE = u32(bytes(self.COMPRESSED_SIZE).ljust(u32.SIZE, b"\x00"))

        def __validate__(self) -> bool:
            return all([
                self.EXTRA_DEST_SIZE != 0
            ])

    # Read footer from tail of data
    footer = Footer(data[-Footer.size():])

    # If the footer is not valid, return the stripped data
    if not is_valid(footer):
        return data[:-4]

    # Bounds, useful for comprehension
    compressed_end   = len(data) - footer.FOOTER_SIZE
    compressed_start = len(data) - footer.COMPRESSED_SIZE
    final_size       = len(data) + footer.EXTRA_DEST_SIZE

    # Create output buffer and cursors
    buffer  = bytearray(final_size)
    in_cur  = compressed_end - 1
    out_cur = final_size     - 1

    # Fill output buffer
    buffer[:len(data)] = data

    # Default presets
    num_flags = 0

    # Loop until we've reached the start of our compressed segment
    while in_cur > compressed_start:
        # Collect more flags
        if num_flags == 0:
            flags     = buffer[in_cur]
            in_cur   -= 1
            num_flags = 8

        # Update flags
        num_flags -= 1
        flags     *= 2

        if flags & 0x100 == 0:
            buffer[out_cur] = buffer[in_cur]
            out_cur -= 1
            in_cur  -= 1
        else:
            length  = buffer[in_cur] // 0x10 + 3
            offset  = (buffer[in_cur] & 0xF) * 0x100 + buffer[in_cur - 1] + 3
            in_cur -= 2
            for i in range(length):
                buffer[out_cur] = buffer[out_cur + offset]
                out_cur -= 1

    return bytes(buffer)

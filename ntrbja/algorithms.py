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

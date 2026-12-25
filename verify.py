"""Check required output, PNG chunk integrity and complete RGB scanlines."""
from pathlib import Path
import struct
import zlib


def verify(path=Path('out/entry.png')):
    assert path.is_file(), f'Missing image: {path}'
    data = path.read_bytes()
    assert len(data) < 1024*1024, 'PNG must be under 1 MiB'
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'Invalid PNG signature'
    offset, kinds, compressed = 8, [], bytearray()
    while offset < len(data):
        assert offset+12 <= len(data), 'Truncated PNG chunk'
        length = struct.unpack_from('>I', data, offset)[0]
        end = offset+12+length
        assert end <= len(data), 'Truncated PNG payload'
        kind = data[offset+4:offset+8]
        payload = data[offset+8:end-4]
        crc = struct.unpack_from('>I', data, end-4)[0]
        assert zlib.crc32(kind+payload)&0xffffffff == crc, 'Invalid PNG CRC'
        if not kinds:
            assert kind == b'IHDR', 'IHDR must be first'
            assert payload == struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0), 'Expected 1024x1024 RGB8 PNG'
        if kind == b'IDAT':
            compressed.extend(payload)
        kinds.append(kind)
        offset = end
        if kind == b'IEND':
            assert not payload and end == len(data), 'Invalid PNG ending'
            break
    assert kinds == [b'IHDR', b'IDAT', b'IEND'], 'Unexpected PNG chunks'
    decoder = zlib.decompressobj()
    pixels = decoder.decompress(compressed, 1024*3073+1)
    assert decoder.eof and not decoder.unused_data, 'Incomplete zlib stream'
    assert len(pixels) == 1024*3073, 'Wrong decoded pixel count'
    assert all(pixels[y*3073] == 0 for y in range(1024)), 'Expected filter-0 rows'
    print(f'PASS {len(data)} bytes')


if __name__ == '__main__':
    verify()

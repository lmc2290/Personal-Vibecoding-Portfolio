"""Read real numeric MATLAB v5 matrices without MATLAB, scipy or numpy."""
import math
import struct
import zlib
from pathlib import Path

def element(buf, pos=0):
    word, length = struct.unpack_from('<II', buf, pos)
    small = word >> 16
    if small:
        return word & 65535, memoryview(buf)[pos+4:pos+4+small], pos+8
    end = pos+8+length
    return word, memoryview(buf)[pos+8:end], end if word == 15 else (end+7)//8*8

class NumericMatrix:
    def __init__(self, dims, dtype, raw):
        formats = {1:'b', 2:'B', 3:'h', 4:'H', 5:'i', 6:'I', 7:'f', 9:'d', 12:'q', 13:'Q'}
        if dtype not in formats:
            raise ValueError(f'Unsupported MAT numeric type {dtype}')
        self.dims = tuple(dims)
        self.fmt = '<'+formats[dtype]
        self.itemsize = struct.calcsize(self.fmt)
        self.raw = bytes(raw)
        if len(self.raw) != math.prod(dims)*self.itemsize:
            raise ValueError('MAT dimensions do not match numeric payload')

    def at(self, *indices):
        if len(indices) != len(self.dims):
            raise IndexError('Dimension mismatch')
        index, stride = 0, 1
        for i, n in zip(indices, self.dims):
            if not 0 <= i < n:
                raise IndexError('MAT index out of range')
            index += i*stride
            stride *= n
        return struct.unpack_from(self.fmt, self.raw, index*self.itemsize)[0]

def load_numeric(path, requested=None):
    data = Path(path).read_bytes()
    if len(data)<128 or data[126:128] != b'IM':
        raise ValueError('Only little-endian MATLAB v5 files are supported')
    matrices = {}
    def parse(buf, offset):
        while offset+8 <= len(buf):
            kind, payload, offset = element(buf, offset)
            if kind == 15:
                parse(zlib.decompress(payload), 0)
            elif kind == 14:
                _, flags, p = element(payload)
                cls, flags2 = struct.unpack_from('<II', flags)
                if cls & 0x800:
                    continue  # complex matrices are deliberately unsupported
                _, dims, p = element(payload, p)
                shape = struct.unpack('<'+'i'*(len(dims)//4), dims)
                _, name, p = element(payload, p)
                name = bytes(name).decode('utf-8')
                if requested is not None and name != requested:
                    continue
                if (cls & 255) not in range(6,16):
                    continue
                dtype, raw, p = element(payload, p)
                matrices[name] = NumericMatrix(shape, dtype, raw)
    parse(data,128)
    if requested is not None:
        if requested not in matrices:
            raise ValueError(f'MAT file lacks numeric matrix {requested}')
        return matrices[requested]
    return matrices

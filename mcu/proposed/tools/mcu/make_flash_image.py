#!/usr/bin/env python3
"""Make the flash HEX / flash BIN from an ELF and check that they cover every flash LOAD segment.

The -j section list is derived from the ELF itself: every allocated, file-backed section
(PROGBITS / INIT_ARRAY / FINI_ARRAY / ARM_EXIDX, nonzero size) whose load address (LMA)
lies in the FlexSPI NOR window 0x30000000..0x3FFFFFFF is included. This picks up
.ram_function (VMA 0x0 in ITCM, LMA in flash), which a hand-written list omitted.

Checks (exit status 1 on failure):
  * every LOAD segment with LMA in flash and nonzero file size is fully present in the HEX,
  * the HEX bytes equal the ELF file bytes of that segment,
  * the flash BIN (0x400 bytes of 0xFF, then the body starting at 0x30000400) equals the
    flash image of the HEX, with 0xFF gap fill.

Usage:
  make_flash_image.py ELF --hex OUT.hex [--bin-flash0 OUT.bin] [--objcopy PATH]
  make_flash_image.py ELF --check-only --hex EXISTING.hex       (verify only, nothing written)
"""
import argparse
import os
import shutil
import struct
import subprocess
import sys
import tempfile

FLASH_LO, FLASH_HI = 0x30000000, 0x40000000
SHF_ALLOC = 0x2
SHT_NOBITS = 8
SHT_FILE_BACKED = {1, 14, 15, 0x70000001}  # PROGBITS, INIT_ARRAY, FINI_ARRAY, ARM_EXIDX
PT_LOAD = 1
BIN_BASE = 0x30000400  # body of the flash BIN starts here; 0x400 bytes of 0xFF precede it


def read_elf(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"\x7fELF" or data[4] != 1 or data[5] != 1:
        sys.exit("not a little-endian ELF32: %s" % path)
    (_t, _m, _v, _entry, phoff, shoff, _fl, _ehs, phentsize, phnum,
     shentsize, shnum, shstrndx) = struct.unpack_from("<HHIIIIIHHHHHH", data, 16)
    segs = []
    for i in range(phnum):
        p_type, p_off, p_vaddr, p_paddr, p_filesz, p_memsz, _pf, _pa = struct.unpack_from(
            "<IIIIIIII", data, phoff + i * phentsize)
        if p_type == PT_LOAD:
            segs.append(dict(off=p_off, vaddr=p_vaddr, paddr=p_paddr, filesz=p_filesz, memsz=p_memsz))
    shdrs = []
    for i in range(shnum):
        shdrs.append(struct.unpack_from("<IIIIIIIIII", data, shoff + i * shentsize))
    stroff = shdrs[shstrndx][4]
    secs = []
    for (name, typ, flags, addr, off, size, *_rest) in shdrs:
        end = data.index(b"\0", stroff + name)
        secs.append(dict(name=data[stroff + name:end].decode(), type=typ, flags=flags,
                         addr=addr, off=off, size=size))
    return data, segs, secs


def lma_of_section(sec, segs):
    """LMA of a file-backed section, from the LOAD segment that holds its file bytes."""
    for s in segs:
        if s["off"] <= sec["off"] < s["off"] + s["filesz"]:
            return s["paddr"] + (sec["off"] - s["off"])
    return None


def flash_sections(secs, segs):
    chosen = []
    for s in secs:
        if not (s["flags"] & SHF_ALLOC) or s["type"] == SHT_NOBITS or s["size"] == 0:
            continue
        if s["type"] not in SHT_FILE_BACKED:
            continue
        lma = lma_of_section(s, segs)
        if lma is not None and FLASH_LO <= lma < FLASH_HI:
            chosen.append((s["name"], lma, s["size"]))
    return chosen


def objcopy_cmd(tool, fmt, names, elf, out, gap=False):
    cmd = [tool, "-O", fmt]
    if gap:
        cmd += ["--gap-fill", "0xff"]
    for n in names:
        cmd += ["-j", n]
    return cmd + [elf, out]


def parse_ihex(path):
    """Yield (address, bytes) data runs from an Intel HEX file."""
    base = 0
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if not line.startswith(":"):
                sys.exit("bad HEX line: %r" % line[:40])
            raw = bytes.fromhex(line[1:])
            if sum(raw) & 0xFF:
                sys.exit("bad HEX checksum: %r" % line[:40])
            n, addr16, rtype = raw[0], (raw[1] << 8) | raw[2], raw[3]
            payload = raw[4:4 + n]
            if rtype == 0x00:
                yield base + addr16, payload
            elif rtype == 0x04:
                base = ((payload[0] << 8) | payload[1]) << 16
            elif rtype in (0x01, 0x02, 0x03, 0x05):
                continue
            else:
                sys.exit("unsupported HEX record type %02x" % rtype)


def section_owned(segs, secs, seg):
    """File-offset ranges of seg that belong to an allocated, file-backed section."""
    owned = bytearray(seg["filesz"])
    for s in secs:
        if not (s["flags"] & SHF_ALLOC) or s["type"] == SHT_NOBITS or s["size"] == 0:
            continue
        lo = max(s["off"], seg["off"])
        hi = min(s["off"] + s["size"], seg["off"] + seg["filesz"])
        if lo < hi:
            owned[lo - seg["off"]:hi - seg["off"]] = b"\x01" * (hi - lo)
    return owned


def check(elf_data, segs, secs, hex_path, bin_path=None):
    flash_segs = [s for s in segs if FLASH_LO <= s["paddr"] < FLASH_HI and s["filesz"] > 0]
    if not flash_segs:
        sys.exit("no flash LOAD segment with file data in ELF")
    base = FLASH_LO
    top = max(s["paddr"] + s["filesz"] for s in flash_segs)
    size = top - base
    image = bytearray(b"\xff" * size)
    cov = bytearray(size)
    outside = 0
    for addr, payload in parse_ihex(hex_path):
        n = len(payload)
        if addr < base or addr + n > top:
            outside += n
            continue
        off = addr - base
        image[off:off + n] = payload
        cov[off:off + n] = b"\x01" * n

    ok = True
    print("LOAD segments with flash LMA (file bytes > 0):")
    to_ff = bytes.maketrans(b"\x00\x01", b"\x00\xff")
    for s in flash_segs:
        off = s["paddr"] - base
        n = s["filesz"]
        own = section_owned(segs, secs, s)
        first = own.find(1)
        # Bytes before the first section byte are ELF header / padding, only allowed at file offset 0.
        lead = n if first < 0 else first
        inner_unowned = 0 if first < 0 else own[first:].count(0)
        hdr_ok = inner_unowned == 0 and (lead == 0 or s["off"] == 0)
        # every section byte of the segment must be in the HEX and equal the ELF bytes
        miss = int.from_bytes(bytes(own), "big") & ~int.from_bytes(bytes(cov[off:off + n]), "big")
        covered = miss == 0
        mask = int.from_bytes(bytes(own).translate(to_ff), "big")
        diff = (int.from_bytes(bytes(image[off:off + n]), "big") ^
                int.from_bytes(bytes(elf_data[s["off"]:s["off"] + n]), "big")) & mask
        same = diff == 0
        seg_ok = covered and same and hdr_ok
        ok = ok and seg_ok
        print("  paddr=0x%08x vaddr=0x%08x filesz=0x%x section_bytes=%d lead_nonsection=%d "
              "covered=%s bytes_match_elf=%s  %s" % (
                  s["paddr"], s["vaddr"], n, own.count(1), lead, covered, same,
                  "OK" if seg_ok else "FAIL"))
    print("HEX data bytes outside flash window (ignored): %d" % outside)

    if bin_path is not None:
        with open(bin_path, "rb") as f:
            b = f.read()
        if b[:0x400] != b"\xff" * 0x400:
            ok = False
            print("BIN: first 0x400 bytes are not 0xFF  FAIL")
        body = b[0x400:]
        want = bytes(image[BIN_BASE - base:BIN_BASE - base + len(body)])
        bin_ok = len(body) == top - BIN_BASE and body == want
        ok = ok and bin_ok
        print("BIN flash0 (%d bytes) matches HEX flash image: %s" % (len(b), bin_ok))
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("elf")
    ap.add_argument("--hex", required=True, help="output HEX (or the existing HEX with --check-only)")
    ap.add_argument("--bin-flash0", help="output flash BIN, offset 0 = 0x30000000")
    ap.add_argument("--objcopy", default=None, help="arm-none-eabi-objcopy path")
    ap.add_argument("--check-only", action="store_true", help="verify an existing HEX, write nothing")
    a = ap.parse_args()

    elf_data, segs, secs = read_elf(a.elf)
    sections = flash_sections(secs, segs)
    names = [n for n, _l, _s in sections]
    print("flash sections (-j list): " + " ".join("-j " + n for n in names))
    for n, lma, sz in sections:
        print("  %-16s LMA=0x%08x size=0x%x" % (n, lma, sz))

    if a.check_only:
        ok = check(elf_data, segs, secs, a.hex, a.bin_flash0)
        print("RESULT: %s" % ("PASS" if ok else "FAIL"))
        sys.exit(0 if ok else 1)

    tool = a.objcopy or (os.path.join(os.environ["ARMGCC_DIR"], "bin", "arm-none-eabi-objcopy")
                         if os.environ.get("ARMGCC_DIR") else shutil.which("arm-none-eabi-objcopy"))
    if not tool:
        sys.exit("arm-none-eabi-objcopy not found (use --objcopy or set ARMGCC_DIR)")
    subprocess.run(objcopy_cmd(tool, "ihex", names, a.elf, a.hex), check=True)
    body_bin = None
    if a.bin_flash0:
        with tempfile.TemporaryDirectory() as td:
            body_bin = os.path.join(td, "body.bin")
            subprocess.run(objcopy_cmd(tool, "binary", names, a.elf, body_bin, gap=True), check=True)
            with open(body_bin, "rb") as f:
                body = f.read()
        with open(a.bin_flash0, "wb") as f:
            f.write(b"\xff" * 0x400 + body)
        body_bin = a.bin_flash0
    ok = check(elf_data, segs, secs, a.hex, body_bin)
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

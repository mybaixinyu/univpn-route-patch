#!/usr/bin/python3
"""Patch UniVPNCS so "Restore Route" runs only when one of its own routes is touched.

    patch_univpncs.py status <UniVPNCS>         prints original | patched | unknown
    patch_univpncs.py apply  <UniVPNCS> <out>   writes the patched binary to <out>

A build is supported only if its whole-file SHA-256 is listed in BUILDS: the patch
hard-codes addresses, so matching bytes at the patch site alone is not enough.
"""
import hashlib
import struct
import sys

IMAGE_BASE = 0x100000000  # __TEXT vmaddr; its file offset is 0

# One entry per supported UniVPNCS build.
BUILDS = {
    "10781.19.0.1214": {
        "original": "426a59bb1342ec5cff995581c9b3d1fbba622b7bcc623dc468a16c9b5b4f19f1",
        "patched": "b47018250efced62a23033d93de71f98a6f5ceb567a4ee685bb7c128c297482d",
        # Handler's rtm_type test: type == 1 || == 3 || == 2 -> route_changed, else other.
        "site": 0x100392C43,
        "site_bytes": (
            "488b45f00fb6480383f9010f8422000000"
            "488b45f00fb6480383f9030f8411000000"
            "488b45f00fb6480383f9020f8544000000"
            "e900000000"),
        "route_changed": 0x100392C7B,  # logs "route changed", then restores
        "other": 0x100392CBA,          # logs "other rt msg type, no need to restore"
        "own_routes": 0x10052FD48,     # head of the list of routes UniVPN added
    },
}

# Layout of a route-list node, and of the routing message the handler receives.
NODE_DST, NODE_MASK, NODE_NEXT = 0x00, 0x08, 0x98
RTM_TYPE, DST_FAMILY, DST_ADDR = 0x03, 0x5D, 0x60  # rt_msghdr is 0x5c bytes; dst sockaddr_in follows


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def identify(data):
    digest = sha256(data)
    for version, build in BUILDS.items():
        for state in ("original", "patched"):
            if build[state] == digest:
                return state, version
    return "unknown", None


def rel8(next_ip, target):
    return struct.pack("b", target - next_ip)


def rel32(next_ip, target):
    return struct.pack("<i", target - next_ip)


def build_code(build):
    site, other, hit = build["site"], build["other"], build["route_changed"]
    size = len(bytes.fromhex(build["site_bytes"]))
    assert site + size == hit, "patch site must end where route_changed begins"
    c = bytearray()
    ip = lambda: site + len(c)
    c += bytes.fromhex("488b45f0")                          # mov  -0x10(%rbp),%rax   ; rt_msghdr*
    c += bytes([0x80, 0x78, RTM_TYPE, 0x03])                # cmpb $3,rtm_type(%rax)  ; ADD/DELETE/CHANGE
    c += b"\x77" + rel8(ip() + 2, other)                    # ja   other
    c += bytes([0x80, 0x78, DST_FAMILY, 0x02])              # cmpb $AF_INET,dst.sa_family(%rax)
    c += b"\x75" + rel8(ip() + 2, other)                    # jne  other
    c += bytes([0x8B, 0x48, DST_ADDR])                      # mov  dst.sin_addr(%rax),%ecx
    c += b"\x48\x8b\x15" + rel32(ip() + 7, build["own_routes"])  # mov own_routes(%rip),%rdx
    loop = ip()
    c += bytes.fromhex("4885d2")                            # test %rdx,%rdx
    c += b"\x74" + rel8(ip() + 2, other)                    # jz   other              ; not one of ours
    c += bytes([0x8B, 0x02])                                # mov  NODE_DST(%rdx),%eax
    c += bytes.fromhex("39c8")                              # cmp  %ecx,%eax
    c += b"\x74" + rel8(ip() + 2, hit)                      # je   route_changed
    c += bytes([0x23, 0x42, NODE_MASK])                     # and  NODE_MASK(%rdx),%eax
    c += bytes.fromhex("7404")                              # jz   next               ; host nodes carry mask 0
    c += bytes.fromhex("39c8")                              # cmp  %ecx,%eax
    c += b"\x74" + rel8(ip() + 2, hit)                      # je   route_changed
    c += b"\x48\x8b\x92" + struct.pack("<i", NODE_NEXT)     # mov  NODE_NEXT(%rdx),%rdx
    c += b"\xeb" + rel8(ip() + 2, loop)                     # jmp  loop
    assert len(c) <= size, "patch does not fit"
    return bytes(c) + b"\x90" * (size - len(c))


def apply(data, version):
    build = BUILDS[version]
    off = build["site"] - IMAGE_BASE
    old = bytes.fromhex(build["site_bytes"])
    if bytes(data[off:off + len(old)]) != old:
        sys.exit("error: bytes at the patch site differ from the recorded original")
    out = bytearray(data)
    out[off:off + len(old)] = build_code(build)
    if sha256(out) != build["patched"]:
        sys.exit("error: patched output does not match the recorded SHA-256")
    return bytes(out)


def main(argv):
    if len(argv) == 3 and argv[1] == "status":
        state, version = identify(open(argv[2], "rb").read())
        print(state if version is None else "%s %s" % (state, version))
        return 0
    if len(argv) == 4 and argv[1] == "apply":
        data = open(argv[2], "rb").read()
        state, version = identify(data)
        if state != "original":
            sys.exit("error: input is '%s', expected an original supported build" % state)
        with open(argv[3], "wb") as f:
            f.write(apply(data, version))
        return 0
    sys.exit(__doc__.strip())


if __name__ == "__main__":
    sys.exit(main(sys.argv))

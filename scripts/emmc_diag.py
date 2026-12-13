"""Diagnostico do eMMC via firehose: o chip grava? apaga? a userdata tem dados?

Usa a GPT do proprio aparelho para achar as particoes pelo nome (serve para outros aparelhos Qualcomm eMMC).

  python emmc_diag.py COM4 userdata     -> SO LEITURA: superblocos ext4, rodape de criptografia, amostras
  python emmc_diag.py COM4 writetest    -> GRAVA 4 KiB de teste em regioes JA ZERADAS de userdata e cache
                                           (pula qualquer regiao com dados) e le de volta
  python emmc_diag.py COM4 erasetest    -> APAGA 8 setores no inicio da particao 'boot' e confere
                                           (destroi o boot.img atual: so use se for regrava-lo depois)

Rode depois de sahara_upload.py. Requer: pip install pyserial
"""
import math
import struct
import sys
import time
import uuid

from fh import FH, SECTOR

BLK = 4096 // SECTOR


def entropy(b):
    c = [0] * 256
    for x in b:
        c[x] += 1
    return -sum(n / len(b) * math.log2(n / len(b)) for n in c if n) if b else 0.0


def part(parts, name):
    for n, first, count in parts:
        if n == name:
            return first, count
    raise SystemExit(f"particao '{name}' nao encontrada na GPT")


def probe_userdata(fh, parts):
    start, count = part(parts, "userdata")
    print(f"userdata: setor {start}, {count * SECTOR / 1e9:.1f} GB")
    _, d = fh.read(start, 8)
    sb = d[1024:2048] if d else b""
    print("superbloco principal:", "ext4" if sb[56:58] == b"\x53\xef" else "ausente")
    for grp in (1, 3, 5, 7, 9, 25, 27, 49):
        _, d = fh.read(start + 32768 * grp * BLK, 8)
        sb = d[:1024] if d else b""
        if sb[56:58] == b"\x53\xef":
            wt = struct.unpack("<I", sb[48:52])[0]
            print(f"  backup grupo {grp}: ext4 UUID={uuid.UUID(bytes=sb[104:120])} "
                  f"ultima_escrita={time.strftime('%Y-%m-%d', time.gmtime(wt)) if wt else '-'}")
        else:
            print(f"  backup grupo {grp}: ausente (bytes nao-zero: {len(d) - d.count(0) if d else '?'})")
    _, d = fh.read(start + count - 32, 32)
    if d:
        magic = struct.unpack("<I", d[:4])[0]
        print(f"rodape (ultimos 16 KiB): magic=0x{magic:08x}"
              f"{' -> criptografia FDE (dados so decifram no proprio aparelho)' if magic == 0xD0B5B1C4 else ''}")
    print("amostras de 64 KiB (dados criptografados = entropia ~8; apagado = 100% zeros):")
    for frac in (0.001, 0.01, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9):
        sec = start + int(count * frac) // BLK * BLK
        _, d = fh.read(sec, 128)
        if d:
            print(f"  {frac:>6.1%}: zeros={d.count(0) / len(d):.0%} entropia={entropy(d):.2f}")


def write_test(fh, parts):
    us, uc = part(parts, "userdata")
    cs, cc = part(parts, "cache")
    regions = [("userdata inicio", us + 64), ("userdata meio", us + (uc // 2) // BLK * BLK),
               ("userdata fim", us + uc - 4096), ("cache", cs + 2048)]
    for name, sec in regions:
        _, before = fh.read(sec, 8)
        if before is None:
            print(f"{name:<16}: falha de leitura")
            continue
        if before.count(0) != len(before):
            print(f"{name:<16}: tem dados, pulado")
            continue
        marker = (f"EMMC-WTEST {name} {time.strftime('%H:%M:%S')} ".encode() * 300)[:4096]
        r = fh.program(sec, marker)
        _, after = fh.read(sec, 8)
        verdict = "GRAVOU" if after == marker else ("NAO GRAVOU" if after == before else "ALTEROU PARCIALMENTE")
        print(f"{name:<16}: program={r} -> {verdict}")


def erase_test(fh, parts):
    bs, _ = part(parts, "boot")
    sec = bs + 8
    _, before = fh.read(sec, 8)
    print("antes: bytes nao-zero =", len(before) - before.count(0))
    print("erase ->", fh.erase(sec, 8))
    _, after = fh.read(sec, 8)
    print("depois: bytes nao-zero =", len(after) - after.count(0),
          "-> APAGOU" if after.count(0) == len(after) and after != before else "-> sem mudanca")


def main():
    if len(sys.argv) != 3 or sys.argv[2] not in ("userdata", "writetest", "erasetest"):
        print(__doc__)
        return 1
    fh = FH(sys.argv[1])
    fh.drain()
    print("configure ->", fh.configure())
    _, parts = fh.gpt()
    if not parts:
        print("nao consegui ler a GPT")
        return 2
    {"userdata": probe_userdata, "writetest": write_test, "erasetest": erase_test}[sys.argv[2]](fh, parts)
    return 0


if __name__ == "__main__":
    sys.exit(main())

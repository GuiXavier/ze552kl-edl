"""Cliente firehose minimo para Qualcomm via porta serial (driver "Qualcomm HS-USB QDLoader 9008", COMx).

Use DEPOIS de enviar o loader com sahara_upload.py. Fala XML direto com o firehose, sem o bkerler/edl,
que no Windows costuma travar na porta serial depois de "Mode detected: firehose".

  python fh.py COM4 gpt                                -> le e mostra a tabela de particoes (LUN 0)
  python fh.py COM4 read <setor_inicial> <qtd> <saida> -> le setores para um arquivo
  python fh.py COM4 dump <nome_particao> <saida>       -> le uma particao inteira pelo nome
  python fh.py COM4 raw '<xml .../>'                   -> envia um comando XML qualquer
  python fh.py COM4 writetest <setor>                  -> GRAVA 4 KiB de teste e le de volta (destrutivo!)

Setores de 512 bytes, physical_partition_number=0 (eMMC). Requer: pip install pyserial
"""
import re
import struct
import sys
import time

import serial

SECTOR = 512


def xml(body):
    return f'<?xml version="1.0" ?><data>{body}</data>'.encode()


class FH:
    def __init__(self, portname):
        self.p = serial.Serial(portname, 115200, timeout=0.2)
        self.buf = b""

    def send(self, body):
        self.p.write(xml(body))

    def _fill(self, timeout):
        end = time.time() + timeout
        while time.time() < end:
            n = self.p.in_waiting
            data = self.p.read(n or 1)
            if data:
                self.buf += data
                return True
        return False

    def responses(self, timeout=5.0):
        """Le pacotes XML ate chegar um <response .../>. Mostra os <log> do firehose."""
        end = time.time() + timeout
        while time.time() < end:
            m = re.search(rb"<\?xml.*?</data>", self.buf, re.S)
            if m:
                pkt = self.buf[m.start():m.end()]
                self.buf = self.buf[m.end():]
                for lg in re.findall(rb'<log value="([^"]*)"', pkt):
                    print("  log:", lg.decode(errors="replace"))
                r = re.search(rb"<response ([^>]*)/>", pkt)
                if r:
                    return r.group(1).decode(errors="replace")
                continue
            self._fill(0.5)
        return None

    def read_raw(self, nbytes, timeout=30.0):
        end = time.time() + timeout
        while len(self.buf) < nbytes and time.time() < end:
            self._fill(1.0)
        data, self.buf = self.buf[:nbytes], self.buf[nbytes:]
        return data

    def drain(self):
        time.sleep(0.3)
        self._fill(0.3)
        junk, self.buf = self.buf, b""
        if junk:
            print(f"  (descartados {len(junk)} bytes pendentes)")

    def configure(self, memory="emmc"):
        self.send(f'<configure MemoryName="{memory}" Verbose="0" AlwaysValidate="0" MaxDigestTableSizeInBytes="2048" '
                  'MaxPayloadSizeToTargetInBytes="1048576" ZlpAwareHost="1" SkipStorageInit="0" />')
        return self.responses(10)

    def read(self, start, count):
        self.send(f'<read SECTOR_SIZE_IN_BYTES="{SECTOR}" num_partition_sectors="{count}" '
                  f'physical_partition_number="0" start_sector="{start}"/>')
        first = self.responses(10)  # ACK com rawmode="true"
        if first is None or 'rawmode="true"' not in first:
            return first, None
        data = self.read_raw(count * SECTOR, timeout=max(30, count * SECTOR / 200000))
        last = self.responses(10)
        return last, data

    def program(self, start, data):
        assert len(data) % SECTOR == 0
        self.send(f'<program SECTOR_SIZE_IN_BYTES="{SECTOR}" num_partition_sectors="{len(data) // SECTOR}" '
                  f'physical_partition_number="0" start_sector="{start}"/>')
        r = self.responses(10)
        if not r or 'rawmode="true"' not in r:
            return f"recusado: {r}"
        self.p.write(data)
        return self.responses(30)

    def erase(self, start, count):
        self.send(f'<erase SECTOR_SIZE_IN_BYTES="{SECTOR}" num_partition_sectors="{count}" '
                  f'physical_partition_number="0" start_sector="{start}"/>')
        return self.responses(60)

    def gpt(self):
        """Retorna (info, [(nome, primeiro_setor, qtd_setores), ...])."""
        _, blob = self.read(0, 34 + 100)
        if not blob:
            return None, []
        hdr = blob[SECTOR:2 * SECTOR]
        if hdr[:8] != b"EFI PART":
            return None, []
        entries_lba, n, esz = struct.unpack("<QII", hdr[72:88])
        last_usable = struct.unpack("<Q", hdr[48:56])[0]
        parts = []
        off = entries_lba * SECTOR
        for i in range(n):
            e = blob[off + i * esz: off + (i + 1) * esz]
            if len(e) < 128 or e[:16] == b"\x00" * 16:
                continue
            first, last = struct.unpack("<QQ", e[32:48])
            parts.append((e[56:128].decode("utf-16-le").rstrip("\x00"), first, last - first + 1))
        return {"entries": n, "last_usable": last_usable}, parts


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    fh = FH(sys.argv[1])
    fh.drain()
    print("configure ->", fh.configure())
    cmd = sys.argv[2]
    if cmd == "gpt":
        info, parts = fh.gpt()
        if not info:
            print("GPT invalida ou leitura falhou")
            return 2
        print(f"GPT ok: {info['entries']} entradas, ultimo setor utilizavel {info['last_usable']} "
              f"(~{(info['last_usable'] + 1) * SECTOR / 1e9:.1f} GB)")
        for name, first, count in parts:
            print(f"  {name:<16} inicio={first:<10} setores={count:<10} ({count * SECTOR / 1048576:.1f} MB)")
    elif cmd == "read":
        start, count, out = int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
        resp, data = fh.read(start, count)
        print("read ->", resp)
        if data:
            open(out, "wb").write(data)
            print(f"salvo {len(data)} bytes em {out}")
    elif cmd == "dump":
        name, out = sys.argv[3], sys.argv[4]
        _, parts = fh.gpt()
        match = [p for p in parts if p[0] == name]
        if not match:
            print("particao nao encontrada:", name)
            return 2
        _, first, count = match[0]
        with open(out, "wb") as f:
            step = 2048  # 1 MiB por leitura
            for s in range(first, first + count, step):
                n = min(step, first + count - s)
                resp, data = fh.read(s, n)
                if not data:
                    print("falha em", s, resp)
                    return 3
                f.write(data)
                print(f"\r  {s - first + n}/{count} setores", end="", flush=True)
        print(f"\nsalvo {name} em {out}")
    elif cmd == "raw":
        fh.send(sys.argv[3])
        print("resp ->", fh.responses(15))
        fh.drain()
    elif cmd == "writetest":
        start = int(sys.argv[3])
        marker = (f"EMMC-WRITE-TEST {time.strftime('%Y-%m-%d %H:%M:%S')} ".encode() * 300)[:4096]
        print("program ->", fh.program(start, marker))
        resp, data = fh.read(start, 8)
        print("readback ->", resp)
        print("PADRAO ENCONTRADO (eMMC grava)" if data == marker else "PADRAO AUSENTE (eMMC NAO gravou)")
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

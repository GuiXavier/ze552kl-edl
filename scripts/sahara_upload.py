"""Envia o programador firehose pelo protocolo Sahara, mesmo quando o HELLO do aparelho se perde.

Problema que resolve: no Windows, com o driver serial da Qualcomm (qcser, "Qualcomm HS-USB QDLoader 9008"),
o PBL manda o pacote HELLO no instante em que enumera, antes de alguem abrir a porta COM, e o pacote se perde.
O bkerler/edl entao detecta "sahara", mas trava ou manda comandos fora de ordem, e o aparelho responde
END_IMAGE_TX com status=1 (comando invalido).

Este script:
  1. fica esperando a porta COM aparecer e a abre no mesmo instante;
  2. consome o HELLO se ele chegar; se nao chegar, manda HELLO_RESP mesmo assim (o PBL esta esperando por ele);
  3. atende os READ_DATA com o arquivo do loader ate o END_IMAGE_TX e manda DONE.

Uso (rode ANTES de conectar o aparelho em EDL):
  python sahara_upload.py COM4 caminho\\do\\loader.bin

Depois use fh.py na mesma porta para falar com o firehose.
Se a sessao "envelhecer" (o aparelho ficou em EDL sem ninguem responder), desconecte, segure Power ~15 s
e entre em EDL de novo com o script ja rodando.
Requer: pip install pyserial
"""
import struct
import sys
import time

import serial

HELLO, HELLO_RESP, READ_DATA, END_IMAGE_TX, DONE, DONE_RESP = 1, 2, 3, 4, 5, 6
READ_DATA_64 = 0x12


def read_packet(port, timeout=3.0):
    port.timeout = timeout
    head = port.read(8)
    if len(head) < 8:
        return None, None, head
    cmd, length = struct.unpack("<II", head)
    rest = port.read(max(0, length - 8))
    return cmd, length, head + rest


def hello_resp(mode=0):
    # cmd, len, version, version_supported, status, mode, reserved*6
    return struct.pack("<IIIIII6I", HELLO_RESP, 0x30, 2, 1, 0, mode, 0, 0, 0, 0, 0, 0)


def main(portname, loader_path):
    loader = open(loader_path, "rb").read()
    print(f"loader: {loader_path} ({len(loader)} bytes)")
    print(f"esperando {portname} aparecer... (conecte o aparelho em EDL agora)", flush=True)
    port = None
    t0 = time.time()
    while port is None:
        try:
            port = serial.Serial(portname, 115200, timeout=1)
        except serial.SerialException:
            if time.time() - t0 > 600:
                print("desisti apos 10 min")
                return 1
            time.sleep(0.02)
    print(f"{portname} aberta apos {time.time() - t0:.1f}s", flush=True)

    cmd, length, raw = read_packet(port, timeout=1.5)
    if cmd == HELLO:
        ver, ver_min, _max_cmd, mode = struct.unpack("<IIII", raw[8:24])
        print(f"HELLO recebido: versao={ver} min={ver_min} modo={mode}", flush=True)
    elif cmd is not None:
        print(f"pacote pendente descartado: cmd=0x{cmd:x} raw={raw.hex()}")
    else:
        print("HELLO nao recebido (perdido); respondendo assim mesmo")

    port.write(hello_resp(0))

    sent = 0
    while True:
        cmd, length, raw = read_packet(port, timeout=5)
        if cmd is None:
            print(f"timeout esperando o aparelho (recebido: {raw.hex() if raw else 'nada'})")
            return 2
        if cmd == READ_DATA:
            image_id, offset, size = struct.unpack("<III", raw[8:20])
        elif cmd == READ_DATA_64:
            image_id, offset, size = struct.unpack("<QQQ", raw[8:32])
        elif cmd == END_IMAGE_TX:
            image_id, status = struct.unpack("<II", raw[8:16])
            print(f"END_IMAGE_TX imagem=0x{image_id:x} status={status} (enviados {sent} bytes)")
            if status != 0:
                print("FALHA: status != 0. Se nenhum READ_DATA foi atendido, e erro de sequencia "
                      "(sessao velha: reinicie o EDL). Se o loader foi lido e falhou no fim, a assinatura "
                      "nao foi aceita (loader errado para este aparelho).")
                return 3
            port.write(struct.pack("<II", DONE, 8))
            cmd, length, raw = read_packet(port, timeout=5)
            print(f"DONE_RESP: {raw.hex() if raw else 'nada'}")
            print("OK: loader aceito e executando (firehose). Agora use fh.py nesta porta.")
            return 0
        elif cmd == HELLO:
            print("HELLO recebido; respondendo")
            port.write(hello_resp(0))
            continue
        else:
            print(f"pacote inesperado cmd=0x{cmd:x}: {raw.hex()}")
            return 4
        chunk = loader[offset:offset + size]
        if len(chunk) < size:
            chunk += b"\x00" * (size - len(chunk))
        port.write(chunk)
        sent += size
        print(f"READ_DATA imagem=0x{image_id:x} offset=0x{offset:x} tam=0x{size:x}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1], sys.argv[2]))

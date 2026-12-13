🌐 [English](partitions_ze552kl.en.md) | **Português**

# Tabela de partições: ASUS ZenFone 3 ZE552KL (Z012D), eMMC de 64 GB

Lida via EDL/firehose de um aparelho com firmware WW 15.0410.18xx (Android 8.0).

- Setores de 512 bytes, `physical_partition_number="0"`.
- GPT com 68 entradas. Último setor utilizável: 122142686.
- Em aparelhos de 32 GB, só `userdata` muda de tamanho.

Use esta tabela para montar `rawprogram0.xml` e `patch0.xml`, ou para saber onde ler e gravar com `fh.py read`.

| # | Partição | Setor inicial | Setores | Tamanho | Observação |
|---|---|---|---|---|---|
| 1 | sbl1 | 34 | 2560 | 1,25 MB | crítica: `sbl1.mbn` |
| 2 | sbl1bak | 2594 | 2560 | 1,25 MB | crítica |
| 3 | rpm | 5154 | 1024 | 512 KB | crítica: `rpm.mbn` |
| 4 | rpmbak | 6178 | 1024 | 512 KB | crítica |
| 5 | tz | 7202 | 4096 | 2 MB | crítica: `tz.mbn` |
| 6 | tzbak | 11298 | 4096 | 2 MB | crítica |
| 7 | devcfg | 15394 | 512 | 256 KB | crítica: `devcfg.mbn` |
| 8 | devcfgbak | 15906 | 512 | 256 KB | crítica |
| 9 | keymaster | 16418 | 512 | 256 KB | `keymaster.mbn` |
| 10 | keymasterbak | 16930 | 512 | 256 KB | |
| 11 | cmnlib | 17442 | 512 | 256 KB | `cmnlib.mbn` |
| 12 | cmnlibbak | 17954 | 512 | 256 KB | |
| 13 | cmnlib64 | 18466 | 512 | 256 KB | `cmnlib64.mbn` |
| 14 | cmnlib64bak | 18978 | 512 | 256 KB | |
| 15 | lksecapp | 19490 | 256 | 128 KB | `lksecapp.mbn` |
| 16 | lksecappbak | 19746 | 256 | 128 KB | |
| 17 | DDR | 20002 | 64 | 32 KB | treino de DDR, gerado pelo aparelho |
| 18 | ssd | 20066 | 16 | 8 KB | |
| 19 | aboot | 20082 | 10240 | 5 MB | crítica: `emmc_appsboot.mbn` (LK/fastboot) |
| 20 | abootbak | 30322 | 10240 | 5 MB | crítica |
| 21 | sec | 40562 | 32 | 16 KB | **exclusiva do aparelho** |
| 22 | devinfo | 65536 | 2048 | 1 MB | **exclusiva** (estado do bootloader) |
| 23 | sysinfo | 98304 | 2048 | 1 MB | |
| 24 | fsg | 100352 | 3072 | 1,5 MB | **exclusiva**: IMEI e calibração de RF |
| 25 | fsc | 103424 | 2 | 1 KB | **exclusiva** |
| 26 | modemst1 | 103426 | 3072 | 1,5 MB | **exclusiva**: IMEI e calibração de RF |
| 27 | modemst2 | 106498 | 3072 | 1,5 MB | **exclusiva**: IMEI e calibração de RF |
| 28 | factory | 109570 | 40960 | 20 MB | **exclusiva** (dados de fábrica ASUS) |
| 29-34 | asuskey … asuskey6 | 150530 … 160770 | 2048 cada | 1 MB cada | **exclusivas** |
| 35 | persistent | 162818 | 2048 | 1 MB | FRP |
| 36 | asusgpt | 164866 | 2048 | 1 MB | |
| 37 | misc | 166914 | 2048 | 1 MB | comandos para o bootloader e a recovery |
| 38 | keystore | 168962 | 1024 | 512 KB | |
| 39 | config | 169986 | 1024 | 512 KB | flag de "desbloqueio OEM" |
| 40 | limits | 171010 | 64 | 32 KB | |
| 41 | mota | 171074 | 1024 | 512 KB | |
| 42 | dip | 172098 | 2048 | 1 MB | |
| 43 | syscfg | 174146 | 1024 | 512 KB | |
| 44 | mcfg | 175170 | 8192 | 4 MB | |
| 45 | apdp | 183362 | 512 | 256 KB | |
| 46 | msadp | 183874 | 512 | 256 KB | |
| 47 | dpo | 184386 | 16 | 8 KB | |
| 48 | splash | 184402 | 22528 | 11 MB | logo de inicialização |
| 49 | abootdebug | 206930 | 4096 | 2 MB | log do bootloader ("ASUS-UPDATE-LOG") |
| 50 | fsgCA | 211026 | 3072 | 1,5 MB | |
| 51 | abootlog | 214098 | 4096 | 2 MB | log do bootloader ("ABOOOT-DEBUG") |
| 52 | oem | 229376 | 32768 | 16 MB | |
| 53 | asdf | 262144 | 131072 | 64 MB | ext4 (logs ASUS) |
| 54 | dsp | 393216 | 32768 | 16 MB | `adspso.bin` |
| 55 | mdtp | 425984 | 65536 | 32 MB | |
| 56 | persist | 491520 | 65536 | 32 MB | **exclusiva**: calibração de sensores |
| 57 | ftm | 557056 | 65536 | 32 MB | |
| 58 | boot | 622592 | 65536 | 32 MB | `boot.img` |
| 59 | recovery | 688128 | 65536 | 32 MB | `recovery.img` |
| 60 | asusfw | 753664 | 98304 | 48 MB | `asusfw.img` |
| 61 | persdata | 851968 | 32768 | 16 MB | |
| 62 | modem | 884736 | 172032 | 84 MB | `NON-HLOS.bin` |
| 63 | ADF | 1056768 | 65536 | 32 MB | ext4 |
| 64 | APD | 1122304 | 425984 | 208 MB | ext4 |
| 65 | cache | 1548288 | 262144 | 128 MB | ext4 |
| 66 | system | 1810432 | 7864320 | 3840 MB | `system.img` (de `system.new.dat`) |
| 67 | userdata | 9674752 | 112467935 | 53,6 GB | ext4, criptografada (FDE) |

As partições **exclusivas** guardam dados únicos de cada aparelho: IMEI, calibração e chaves. Elas não existem em nenhuma ROM. Faça backup delas com `fh.py dump <nome> <arquivo>` antes de qualquer reparo e **nunca publique esses arquivos**.

Onde gravar cada arquivo da pasta `firmware-update/` das ROMs oficiais: veja o `META-INF/com/google/android/updater-script` do zip. As versões com sufixo `_00460e1` são idênticas às sem sufixo.

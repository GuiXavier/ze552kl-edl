🌐 [English](README.en.md) | **Português**

# ZenFone 3 ZE552KL (Z012D): diagnóstico e acesso por EDL (9008) no Windows

Notas e scripts de um diagnóstico real de um ZE552KL que **travava no logo da ASUS**. O fastboot
funcionava, mas nenhum firmware resolvia. O que está aqui:

- como colocar o ZE552KL em **EDL (Qualcomm 9008)** pelo ponto de teste;
- qual **programador firehose** o aparelho aceita (o "da ASUS" não serve, veja abaixo);
- scripts em Python que **funcionam onde o `bkerler/edl` trava no Windows** (porta serial);
- a **tabela de partições** completa ([docs/particoes_ze552kl.md](docs/particoes_ze552kl.md));
- como testar se o **eMMC ainda grava**.

> ⚠️ Use por sua conta e risco. EDL dá acesso direto à memória: gravar a coisa errada em `sbl1`, `tz`,
> `rpm` ou `aboot` deixa o aparelho sem boot. **Leia antes de gravar** e faça backup das partições
> exclusivas (IMEI e calibração) antes de qualquer reparo.

---

## Sintoma e resultado do caso que originou este repositório

- O aparelho trava no logo da ASUS e não aparece no USB. O fastboot (Vol+ e Power) funciona.
- O bootloader `O-CS4` (Oreo) está desbloqueado, mas com `critical unlocked: false` e `get_unlock_ability: 0`.
- Gravar boot, system e recovery pelo fastboot responde "OKAY", mas **nada muda**. Nem TWRP nem a recovery
  original abrem: voltam para o fastboot em cerca de 10 s.
- Pelo EDL, com os scripts daqui:
  - a leitura do eMMC está perfeita (`aboot` e `sbl1` idênticos byte a byte aos oficiais);
  - **toda gravação falha** (`program` → `NAK`, "Read back verify failed") em qualquer região;
  - o comando **`erase` funciona**.
- **Diagnóstico: eMMC com defeito (não programa mais).** Software não resolve; é preciso trocar o eMMC.

Se o seu aparelho tem o mesmo padrão (o fastboot diz "OKAY", mas nada muda), rode o `emmc_diag.py writetest`
antes de perder horas regravando firmware.

---

## 1. Entrar em EDL (9008)

Os botões (Vol+ e Vol-, ou Vol+ e Power) **só levam ao fastboot** no ZE552KL. O caminho garantido é o ponto de teste:

1. Remova a traseira de vidro com calor (cerca de 80 °C) e a tampa plástica interna (parafusos Phillips).
2. O ponto de teste são **dois pads minúsculos lado a lado**, no lado direito da placa, logo acima da bateria
   e à esquerda do parafuso do canto inferior direito, abaixo da blindagem metálica grande.
   Os pads são os marcados em vermelho, apontados pela seta "CONNECT 2 PIN FOR EDL MODE":

   <a href="http://www.progkes.com/2020/12/testpoint-edl-asus-zenfone-3-z012d.html"><img src="https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEjLm3XCp5GLUoWieYi6-9CiHJ2AB6hhtfpVUO9iVlX85fsHAV5VVUFuFxjxv_ZT_nRWh8-pjlyhgizkMcNuu4i4ZlKBY10Qc-P6-jktcTT4dqbtvsPCDgCCGFM1-p8vGq53KQe-moHRmE0/s1600/20201125_123202.jpg" alt="Ponto de teste EDL do ZE552KL: dois pads acima da bateria, à direita, ao lado do parafuso" width="480"></a>

   *Foto: [progkes.com (MEDIACAREID-FIX)](http://www.progkes.com/2020/12/testpoint-edl-asus-zenfone-3-z012d.html), exibida a partir do endereço original.*
   *Se a imagem não carregar, veja as cópias no Internet Archive:
   [foto](https://web.archive.org/web/20261213175827/https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEjLm3XCp5GLUoWieYi6-9CiHJ2AB6hhtfpVUO9iVlX85fsHAV5VVUFuFxjxv_ZT_nRWh8-pjlyhgizkMcNuu4i4ZlKBY10Qc-P6-jktcTT4dqbtvsPCDgCCGFM1-p8vGq53KQe-moHRmE0/s1600/20201125_123202.jpg) ·
   [postagem](https://web.archive.org/web/20261213175845/http://www.progkes.com/2020/12/testpoint-edl-asus-zenfone-3-z012d.html).*
3. Com o aparelho **desligado** e a bateria conectada: encoste uma pinça nos 2 pads, conecte o USB,
   espere cerca de 2 s e **solte a pinça**.
4. No Gerenciador de Dispositivos aparece `QUSB_BULK` ou `Qualcomm HS-USB QDLoader 9008`
   (`USB\VID_05C6&PID_9008`).

**Segure a pinça só até o loader ser enviado.** Enquanto você segura, o eMMC fica inacessível. Se soltar
antes de algum programa responder ao aparelho, ele reinicia e o dispositivo some.

## 2. Driver

Funcionou com o driver serial da Qualcomm **`qcser.inf` 2.1.4.4** (aparece como "Qualcomm USB QDLoader",
assinado e distribuído pela Telit; disponível no Snappy Driver Installer Origin). Ele cria uma porta **COMx**.

Alternativa: driver WinUSB pelo [Zadig](https://zadig.akeo.ie), para usar o `bkerler/edl` em modo USB.

## 3. Qual firehose usar

O ZE552KL tem secure boot, mas os bootloaders oficiais da ASUS (`sbl1`, `tz`, `aboot`, `rpm`) **não são
assinados com a chave da ASUS**: usam a raiz **QCT Root CA 1** da Qualcomm.

| Campo do certificado do `sbl1.mbn` oficial | Valor |
|---|---|
| HW_ID | `000460E100290021` (MSM8953, OEM 0x0029, modelo 0x0021) |
| Raiz (hash, início) | `cc3153a80293939b` |
| Intermediário (hash, início) | `d716abb6eb5fd909` |

O loader que **funcionou** (aceito com `END_IMAGE_TX status=0`) tem exatamente esses valores:

```
bkerler/Loaders  →  qualcomm/factory/msm8953/000460e100290021_cc3153a80293939b_fhprg_peek.bin
SHA256 95bf81747adc97de42dfeed66fad3e2a632df686547f5a8a8cc188df9d9a8feb
```

Baixe do repositório [bkerler/Loaders](https://github.com/bkerler/Loaders). Ele não é redistribuído aqui.

O arquivo `asus_wingtech/000460e1143a8953_18000eb7c3a236d5_fhprg_peek.bin`, assinado com a chave da ASUS,
provavelmente **não** é aceito pelo ZE552KL, porque a cadeia de certificados é outra. Loaders genéricos de
MSM8953 de outras marcas também não funcionam.

Para conferir a cadeia de um loader ou de um `sbl1`: os certificados X.509 estão embutidos no ELF. O hash
SHA-256 do certificado raiz é o "PK hash" que o aparelho exige.

## 4. Enviar o loader e falar com o firehose

```powershell
pip install pyserial
cd scripts

# 1) Rode ANTES de conectar o aparelho em EDL. Ele espera a COM aparecer:
python sahara_upload.py COM4 C:\caminho\000460e100290021_cc3153a80293939b_fhprg_peek.bin
#    → "OK: loader aceito e executando (firehose)"

# 2) Comandos do firehose, na mesma porta:
python fh.py COM4 gpt                      # tabela de partições
python fh.py COM4 dump persist persist.img # backup de uma partição pelo nome
python fh.py COM4 read 20082 10240 aboot.bin
```

**Por que não usar só o `bkerler/edl`?** No Windows, com o driver serial `qcser`, o PBL manda o HELLO do
protocolo Sahara antes de a porta ser aberta, e o pacote se perde. O `edl` mostra "Mode detected: sahara"
e trava, ou manda comandos fora de ordem, e o aparelho responde `END_IMAGE_TX status=1`. Depois de o loader
subir, o `edl --serial` também travou em "Mode detected: firehose". O `sahara_upload.py` responde direto
ao estado em que o PBL está, e o `fh.py` fala XML com o firehose sem depender do `edl`.

## 5. Testar o eMMC

```powershell
python emmc_diag.py COM4 userdata    # só leitura: superblocos, criptografia, amostras
python emmc_diag.py COM4 writetest   # grava 4 KiB só em áreas JÁ ZERADAS de userdata/cache e confere
python emmc_diag.py COM4 erasetest   # apaga 8 setores do boot e confere (destrói o boot.img atual)
```

Como interpretar:

| Gravação | Apagar | Diagnóstico |
|---|---|---|
| GRAVOU | — | eMMC ok: dá para regravar boot, system e recovery pelo EDL (`fh.py` / `program`) |
| NAO GRAVOU em todas as regiões | APAGOU | eMMC não programa mais: **troca do eMMC** |
| NAO GRAVOU só em algumas | — | possível proteção de escrita por grupo: investigar com uma caixa ISP (UFI, Easy-JTAG, Medusa) |

O fastboot apaga antes de gravar. Por isso, num eMMC nesse estado, `fastboot flash` e `fastboot -w`
**zeram** a partição e não gravam nada: os dados se perdem.

---

## Programas e drivers usados

Nenhum binário é redistribuído aqui: são de terceiros, e vários são proprietários. Baixe das fontes
oficiais e confira o **SHA-256**. Os hashes abaixo são dos arquivos que funcionaram neste caso.

### Drivers (Windows 10/11 x64)

| Para quê | Driver | Versão | Onde obter |
|---|---|---|---|
| Fastboot (`VID_0B05&PID_4DAF`) | ASUS Android Bootloader Interface (`android_winusb.inf`, assinado pela ASUSTeK) | 8.0.0.3 (16/03/2015) | [Snappy Driver Installer Origin](https://www.glenn.delahoy.com/snappy-driver-installer-origin/), pacote `DP_xMobile_Android`, ou [suporte da ASUS para o ZE552KL](https://www.asus.com/supportonly/zenfone%203%20(ze552kl)/helpdesk_download/) |
| EDL 9008 (`VID_05C6&PID_9008`) | Qualcomm USB QDLoader (`qcser.inf`, assinado pela Telit) → cria a porta COMx | 2.1.4.4 (17/03/2021) | [Snappy Driver Installer Origin](https://www.glenn.delahoy.com/snappy-driver-installer-origin/): escolha "Qualcomm USB QDLoader **2.1.4.4**" |
| EDL via libusb (alternativa) | WinUSB pelo Zadig | Zadig 2.9 | [zadig.akeo.ie](https://zadig.akeo.ie) ([release oficial](https://github.com/pbatard/libwdi/releases/tag/v1.5.1)) |

SHA-256 dos arquivos instalados (em `C:\Windows\System32\DriverStore\FileRepository\...`):

```
# ASUS Android Bootloader Interface 8.0.0.3
f47fbbe63b9d4220c3de014d03782eca61702034074c902a9cf4eb4b1e990dab  android_winusb.inf
8d2e15e4f68511793f17f1bfdea4cda8307299d198205f57c124b46ccf2eeea9  androidwinusba64.cat

# Qualcomm USB QDLoader 2.1.4.4
9cb41d9d6e817d97a79da75bb44a0c626174a6722d5688237fd2ebd4c5d24ed3  qcser.inf
b0f639aa3635407c45256010c7555b2e562e141172fb2a0fc4944752a84aebc5  qcser.cat
1a1b1a1762154872d91a8275d072c6d112fb84a0c21c4ec4cc389cea0e826873  qcusbser.sys
```

No Snappy Driver Installer, marque **só** o driver indicado e prefira os assinados. Os marcados "Não assinado"
exigem desativar a verificação de assinatura do Windows. Evite os `android_winusb.inf` que vêm em "kits de root":
alguns foram modificados e o Windows recusa com "o hash do arquivo não está presente no catálogo".

### Programas

| Programa | Versão usada | Onde obter |
|---|---|---|
| Python | 3.14 | [python.org](https://www.python.org/downloads/) |
| pyserial (para os scripts daqui) | 3.5 | `pip install -r requirements.txt` |
| platform-tools (adb/fastboot) | 37.0.x | [developer.android.com](https://developer.android.com/tools/releases/platform-tools) |
| bkerler/edl (opcional) | edlclient 3.62, commit `2ce7cf2d8e77` | [github.com/bkerler/edl](https://github.com/bkerler/edl) |
| Loader firehose | commit `fec03d4441da` de `bkerler/Loaders` | [qualcomm/factory/msm8953/](https://github.com/bkerler/Loaders/tree/main/qualcomm/factory/msm8953), SHA-256 na seção 3 |
| Firmware oficial | WW 15.0410.1807.75 (Android 8.0, o último) | [suporte da ASUS para o ZE552KL](https://www.asus.com/supportonly/zenfone%203%20(ze552kl)/helpdesk_download/) |

### Instalando o bkerler/edl no Windows com Python 3.14 (opcional)

Os scripts deste repositório **não precisam** do `edl`. Se quiser usá-lo mesmo assim, há três tropeços conhecidos:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip

# 1) pylzma não tem wheel para 3.14 e pede o Visual C++ Build Tools.
#    Instale as dependências sem ele (não é usado para eMMC/firehose):
$req = (Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/bkerler/edl/master/requirements.txt).Content
.\venv\Scripts\python.exe -m pip install ($req -split "`n" | % { $_.Trim() } | ? { $_ -and $_ -notmatch '^#|pylzma' })
.\venv\Scripts\python.exe -m pip install --no-deps https://github.com/bkerler/edl/archive/refs/heads/master.zip

# 2) O pacote instala edlclient\edl.py como um link simbólico quebrado (o conteúdo é "../edl.py").
#    Substitua pelo arquivo real:
Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/bkerler/edl/master/edl.py `
  -OutFile .\venv\Lib\site-packages\edlclient\edl.py

# 3) Falta a libusb-1.0.dll para o modo USB (WinUSB/Zadig):
.\venv\Scripts\python.exe -m pip install libusb-package
Copy-Item (.\venv\Scripts\python.exe -c "import libusb_package; print(libusb_package.get_library_path())") .\venv\Scripts\
$env:PATH = "$PWD\venv\Scripts;$env:PATH"

# O edl também quer uma pasta "logs" no diretório atual quando usado com --debugmode:
New-Item -ItemType Directory -Force logs | Out-Null
```

---

## Notas sobre o fastboot do ZE552KL (bootloader Oreo `O-CS4`)

- O driver "ASUS Android Bootloader Interface" **8.0.0.3** (assinado pela ASUSTeK) funciona.
  O `android_winusb.inf` de alguns "kits de root" vem modificado e falha com "hash não está no catálogo".
- `fastboot boot <img>` **não é suportado**: trava em "Booting".
- `fastboot oem device-info` mostra o desbloqueio, o BOOT_COUNT e outras informações.
  `fastboot flashing get_unlock_ability` mostra se o desbloqueio crítico é possível.
- Para gravar a `system` pelo fastboot, converta `system.new.dat` em `system.img`
  (`system.transfer.list` versão 4; qualquer `sdat2img` serve).
- **Não grave `sbl1`/`aboot` de Marshmallow** (ROMs RAW 13.x) num aparelho com bootloader Oreo:
  o anti-rollback pode deixar o aparelho preso no 9008.

## Créditos

- [bkerler/edl](https://github.com/bkerler/edl) e [bkerler/Loaders](https://github.com/bkerler/Loaders)
- Foto do ponto de teste: [progkes.com](http://www.progkes.com/2020/12/testpoint-edl-asus-zenfone-3-z012d.html)

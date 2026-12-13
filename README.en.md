🌐 **English** | [Português](README.md)

# ZenFone 3 ZE552KL (Z012D): diagnosis and EDL (9008) access on Windows

Notes and scripts from a real diagnosis of a ZE552KL that was **stuck on the ASUS logo**. Fastboot worked, but
no firmware fixed it. This repository covers:

- how to put the ZE552KL into **EDL (Qualcomm 9008)** using the test point;
- which **firehose programmer** the device accepts (the "ASUS" one does not work, see below);
- Python scripts that **work where `bkerler/edl` hangs on Windows** (serial port);
- the full **partition table** ([docs/partitions_ze552kl.en.md](docs/partitions_ze552kl.en.md));
- how to test whether the **eMMC can still be written**.

The scripts print their messages in Portuguese; the commands and arguments are the same.

> ⚠️ Use at your own risk. EDL gives direct access to the storage: writing the wrong thing to `sbl1`, `tz`,
> `rpm` or `aboot` leaves the device unable to boot. **Read before you write**, and back up the
> device-unique partitions (IMEI and calibration) before any repair.

---

## Symptoms and outcome of the case behind this repository

- The device hangs on the ASUS logo and does not show up on USB. Fastboot (Vol+ and Power) works.
- The `O-CS4` (Oreo) bootloader is unlocked, but reports `critical unlocked: false` and `get_unlock_ability: 0`.
- Flashing boot, system and recovery over fastboot returns "OKAY", but **nothing changes**. Neither TWRP nor the
  stock recovery opens: the device falls back to fastboot after about 10 s.
- Over EDL, with the scripts here:
  - eMMC reads are perfect (`aboot` and `sbl1` are byte-for-byte identical to the official files);
  - **every write fails** (`program` → `NAK`, "Read back verify failed") in every region;
  - the **`erase` command works**.
- **Diagnosis: faulty eMMC (it can no longer program data).** Software cannot fix it; the eMMC must be replaced.

If your device shows the same pattern (fastboot says "OKAY", but nothing changes), run
`emmc_diag.py writetest` before spending hours reflashing firmware.

---

## 1. Entering EDL (9008)

On the ZE552KL, the buttons (Vol+ and Vol-, or Vol+ and Power) **only lead to fastboot**. The reliable way in is the
test point:

1. Remove the glass back with heat (about 80 °C), then the inner plastic cover (Phillips screws).
2. The test point is **two tiny pads side by side**, on the right side of the board, just above the battery,
   left of the bottom-right screw and below the large metal shield.
   They are the pads marked in red, where the "CONNECT 2 PIN FOR EDL MODE" arrow points:

   <a href="http://www.progkes.com/2020/12/testpoint-edl-asus-zenfone-3-z012d.html"><img src="https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEjLm3XCp5GLUoWieYi6-9CiHJ2AB6hhtfpVUO9iVlX85fsHAV5VVUFuFxjxv_ZT_nRWh8-pjlyhgizkMcNuu4i4ZlKBY10Qc-P6-jktcTT4dqbtvsPCDgCCGFM1-p8vGq53KQe-moHRmE0/s1600/20201125_123202.jpg" alt="ZE552KL EDL test point: two pads above the battery, on the right, next to the screw" width="480"></a>

   *Photo: [progkes.com (MEDIACAREID-FIX)](http://www.progkes.com/2020/12/testpoint-edl-asus-zenfone-3-z012d.html), shown from its original address.*
   *If the image does not load, see the copies on the Internet Archive:
   [photo](https://web.archive.org/web/20261213175827/https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEjLm3XCp5GLUoWieYi6-9CiHJ2AB6hhtfpVUO9iVlX85fsHAV5VVUFuFxjxv_ZT_nRWh8-pjlyhgizkMcNuu4i4ZlKBY10Qc-P6-jktcTT4dqbtvsPCDgCCGFM1-p8vGq53KQe-moHRmE0/s1600/20201125_123202.jpg) ·
   [post](https://web.archive.org/web/20261213175845/http://www.progkes.com/2020/12/testpoint-edl-asus-zenfone-3-z012d.html).*
3. With the device **powered off** and the battery connected: short the 2 pads with tweezers, plug in USB,
   wait about 2 s, then **release the tweezers**.
4. Device Manager shows `QUSB_BULK` or `Qualcomm HS-USB QDLoader 9008` (`USB\VID_05C6&PID_9008`).

**Hold the tweezers only until the loader has been sent.** While you hold them, the eMMC is inaccessible. If you
release them before a program has answered the device, it reboots and disappears.

## 2. Driver

What worked was the Qualcomm serial driver **`qcser.inf` 2.1.4.4** (it shows up as "Qualcomm USB QDLoader",
signed and distributed by Telit; available through Snappy Driver Installer Origin). It creates a **COMx** port.

Alternative: the WinUSB driver via [Zadig](https://zadig.akeo.ie), to use `bkerler/edl` in USB mode.

## 3. Which firehose to use

The ZE552KL has secure boot, but the official ASUS bootloaders (`sbl1`, `tz`, `aboot`, `rpm`) **are not signed
with the ASUS key**: they chain to Qualcomm's **QCT Root CA 1**.

| Field in the official `sbl1.mbn` certificate | Value |
|---|---|
| HW_ID | `000460E100290021` (MSM8953, OEM 0x0029, model 0x0021) |
| Root (hash, prefix) | `cc3153a80293939b` |
| Intermediate (hash, prefix) | `d716abb6eb5fd909` |

The loader that **worked** (accepted with `END_IMAGE_TX status=0`) has exactly these values:

```
bkerler/Loaders  →  qualcomm/factory/msm8953/000460e100290021_cc3153a80293939b_fhprg_peek.bin
SHA256 95bf81747adc97de42dfeed66fad3e2a632df686547f5a8a8cc188df9d9a8feb
```

Download it from the [bkerler/Loaders](https://github.com/bkerler/Loaders) repository. It is not redistributed here.

The file `asus_wingtech/000460e1143a8953_18000eb7c3a236d5_fhprg_peek.bin`, signed with the ASUS key, is probably
**not** accepted by the ZE552KL, because its certificate chain is different. Generic MSM8953 loaders from other
brands do not work either.

To check the chain of a loader or of an `sbl1`: the X.509 certificates are embedded in the ELF. The SHA-256 of
the root certificate is the "PK hash" the device requires.

## 4. Sending the loader and talking to the firehose

```powershell
pip install pyserial
cd scripts

# 1) Run this BEFORE connecting the device in EDL. It waits for the COM port to appear:
python sahara_upload.py COM4 C:\path\000460e100290021_cc3153a80293939b_fhprg_peek.bin
#    → "OK: loader aceito e executando (firehose)"  (loader accepted and running)

# 2) Firehose commands, on the same port:
python fh.py COM4 gpt                      # partition table
python fh.py COM4 dump persist persist.img # back up a partition by name
python fh.py COM4 read 20082 10240 aboot.bin
```

**Why not just use `bkerler/edl`?** On Windows with the `qcser` serial driver, the PBL sends the Sahara HELLO
before the port is opened, and the packet is lost. `edl` prints "Mode detected: sahara" and hangs, or sends
commands out of order, and the device answers `END_IMAGE_TX status=1`. After the loader was up, `edl --serial`
also hung at "Mode detected: firehose". `sahara_upload.py` answers the PBL in whatever state it is in, and
`fh.py` speaks XML to the firehose without depending on `edl`.

## 5. Testing the eMMC

```powershell
python emmc_diag.py COM4 userdata    # read-only: superblocks, encryption, samples
python emmc_diag.py COM4 writetest   # writes 4 KiB only to ALREADY-ZERO areas of userdata/cache and checks
python emmc_diag.py COM4 erasetest   # erases 8 sectors of boot and checks (destroys the current boot.img)
```

How to read the results (the scripts print `GRAVOU` = written, `NAO GRAVOU` = not written, `APAGOU` = erased):

| Write | Erase | Diagnosis |
|---|---|---|
| Written | — | eMMC is fine: you can reflash boot, system and recovery over EDL (`fh.py` / `program`) |
| Not written in any region | Erased | eMMC can no longer program data: **replace the eMMC** |
| Not written in some regions only | — | possible group write protection: investigate with an ISP box (UFI, Easy-JTAG, Medusa) |

Fastboot erases before it writes. So on an eMMC in this state, `fastboot flash` and `fastboot -w` **zero out**
the partition and write nothing: the data is lost.

---

## Software and drivers used

No binaries are redistributed here: they belong to third parties, and several are proprietary. Download them from
the official sources and check the **SHA-256**. The hashes below are from the files that worked in this case.

### Drivers (Windows 10/11 x64)

| Purpose | Driver | Version | Where to get it |
|---|---|---|---|
| Fastboot (`VID_0B05&PID_4DAF`) | ASUS Android Bootloader Interface (`android_winusb.inf`, signed by ASUSTeK) | 8.0.0.3 (2015-03-16) | [Snappy Driver Installer Origin](https://www.glenn.delahoy.com/snappy-driver-installer-origin/), `DP_xMobile_Android` pack, or [ASUS support for the ZE552KL](https://www.asus.com/supportonly/zenfone%203%20(ze552kl)/helpdesk_download/) |
| EDL 9008 (`VID_05C6&PID_9008`) | Qualcomm USB QDLoader (`qcser.inf`, signed by Telit) → creates a COMx port | 2.1.4.4 (2021-03-17) | [Snappy Driver Installer Origin](https://www.glenn.delahoy.com/snappy-driver-installer-origin/): pick "Qualcomm USB QDLoader **2.1.4.4**" |
| EDL via libusb (alternative) | WinUSB through Zadig | Zadig 2.9 | [zadig.akeo.ie](https://zadig.akeo.ie) ([official release](https://github.com/pbatard/libwdi/releases/tag/v1.5.1)) |

SHA-256 of the installed files (under `C:\Windows\System32\DriverStore\FileRepository\...`):

```
# ASUS Android Bootloader Interface 8.0.0.3
f47fbbe63b9d4220c3de014d03782eca61702034074c902a9cf4eb4b1e990dab  android_winusb.inf
8d2e15e4f68511793f17f1bfdea4cda8307299d198205f57c124b46ccf2eeea9  androidwinusba64.cat

# Qualcomm USB QDLoader 2.1.4.4
9cb41d9d6e817d97a79da75bb44a0c626174a6722d5688237fd2ebd4c5d24ed3  qcser.inf
b0f639aa3635407c45256010c7555b2e562e141172fb2a0fc4944752a84aebc5  qcser.cat
1a1b1a1762154872d91a8275d072c6d112fb84a0c21c4ec4cc389cea0e826873  qcusbser.sys
```

In Snappy Driver Installer, tick **only** the driver listed above and prefer signed ones. Drivers marked
"unsigned" require turning off Windows driver signature enforcement. Avoid the `android_winusb.inf` files bundled
in "root kits": some have been modified, and Windows rejects them with "the hash for the file is not present in the
specified catalog file".

### Software

| Program | Version used | Where to get it |
|---|---|---|
| Python | 3.14 | [python.org](https://www.python.org/downloads/) |
| pyserial (for the scripts here) | 3.5 | `pip install -r requirements.txt` |
| platform-tools (adb/fastboot) | 37.0.x | [developer.android.com](https://developer.android.com/tools/releases/platform-tools) |
| bkerler/edl (optional) | edlclient 3.62, commit `2ce7cf2d8e77` | [github.com/bkerler/edl](https://github.com/bkerler/edl) |
| Firehose loader | commit `fec03d4441da` of `bkerler/Loaders` | [qualcomm/factory/msm8953/](https://github.com/bkerler/Loaders/tree/main/qualcomm/factory/msm8953), SHA-256 in section 3 |
| Official firmware | WW 15.0410.1807.75 (Android 8.0, the last one) | [ASUS support for the ZE552KL](https://www.asus.com/supportonly/zenfone%203%20(ze552kl)/helpdesk_download/) |

### Installing bkerler/edl on Windows with Python 3.14 (optional)

The scripts in this repository **do not need** `edl`. If you want to use it anyway, there are three known
stumbling blocks:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip

# 1) pylzma has no wheel for 3.14 and asks for Visual C++ Build Tools.
#    Install the dependencies without it (it is not used for eMMC/firehose):
$req = (Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/bkerler/edl/master/requirements.txt).Content
.\venv\Scripts\python.exe -m pip install ($req -split "`n" | % { $_.Trim() } | ? { $_ -and $_ -notmatch '^#|pylzma' })
.\venv\Scripts\python.exe -m pip install --no-deps https://github.com/bkerler/edl/archive/refs/heads/master.zip

# 2) The package installs edlclient\edl.py as a broken symlink (its content is "../edl.py").
#    Replace it with the real file:
Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/bkerler/edl/master/edl.py `
  -OutFile .\venv\Lib\site-packages\edlclient\edl.py

# 3) libusb-1.0.dll is missing for USB mode (WinUSB/Zadig):
.\venv\Scripts\python.exe -m pip install libusb-package
Copy-Item (.\venv\Scripts\python.exe -c "import libusb_package; print(libusb_package.get_library_path())") .\venv\Scripts\
$env:PATH = "$PWD\venv\Scripts;$env:PATH"

# edl also expects a "logs" folder in the current directory when run with --debugmode:
New-Item -ItemType Directory -Force logs | Out-Null
```

---

## Notes on the ZE552KL fastboot (Oreo `O-CS4` bootloader)

- The "ASUS Android Bootloader Interface" driver **8.0.0.3** (signed by ASUSTeK) works.
  The `android_winusb.inf` in some "root kits" has been modified and fails with "hash not present in catalog".
- `fastboot boot <img>` **is not supported**: it hangs at "Booting".
- `fastboot oem device-info` shows the unlock state, BOOT_COUNT and other details.
  `fastboot flashing get_unlock_ability` shows whether a critical unlock is possible.
- To flash `system` over fastboot, convert `system.new.dat` to `system.img`
  (`system.transfer.list` version 4; any `sdat2img` will do).
- **Do not flash Marshmallow `sbl1`/`aboot`** (13.x RAW ROMs) on a device with an Oreo bootloader:
  anti-rollback can leave it stuck in 9008.

## Credits

- [bkerler/edl](https://github.com/bkerler/edl) and [bkerler/Loaders](https://github.com/bkerler/Loaders)
- Test point photo: [progkes.com](http://www.progkes.com/2020/12/testpoint-edl-asus-zenfone-3-z012d.html)

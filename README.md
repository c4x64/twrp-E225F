# twrp-E225F — TWRP for Samsung Galaxy F22 (SM-E225F)

Device tree and CI for building **TWRP recovery** for `f22`
(Samsung Galaxy F22 4G, MediaTek MT6769T / Helio G80).

Based on `akhil1999/twrp_device_samsung_f22@twrp_11`, ported into this repo
under `device/samsung/f22/` with the original prebuilt kernel (`Image.gz`,
4.14.186), `dtb` and `dtbo.img`.

## Build (GitHub Actions)

Workflow: `.github/workflows/build-twrp.yml`

- `twrp_branch` — `twrp-12.1` (TWRP 3.7.x stable line) or `twrp-14.1`
  (current development line)
- `kernel_artifact_run` — optional `customKernelF22` run id; when set, the
  kernel `Image` from that run replaces the stock prebuilt `Image.gz`

Artifacts: `recovery.img` (flash via `fastboot`/TWRP) and `recovery.tar`
(Odin AP slot, `SEANDROIDENFORCE` appended by `bootimg.mk`).

## Local build

```sh
repo init --depth=1 -u https://github.com/minimal-manifest-twrp/platform_manifest_twrp_aosp.git -b twrp-12.1
repo sync -c -j8 --force-sync --no-clone-bundle --no-tags
mkdir -p device/samsung
cp -a twrp-E225F/device/samsung/f22 device/samsung/f22
source build/envsetup.sh
lunch twrp_f22-eng
mka recoveryimage -j$(nproc)
```

Output: `out/target/product/f22/recovery.img` + `recovery.tar`.

## Device notes

- A-only device, separate `recovery` partition (32 MiB), dynamic partitions
  (`system`, `vendor`, `product`, `odm` in `super`).
- Boot header v2, pagesize 2048, kernel base `0x40078000`, prebuilt `dtb`
  and `dtbo.img` from stock Android 11/13 firmware.
- `TW_INCLUDE_CRYPTO` is off in this tree; FBE/metadata decryption is not
  enabled.
- Prebuilts now come from the final stock firmware **E225FXXSCDYE1**
  (Android 13, `TP1A.220624.014`, kernel `4.14.186-27270957`, May 2025),
  dumped from the device's `recovery`/`dtbo` partitions (the recovery kernel is
  the one built to run a recovery ramdisk on this hardware):
  - `prebuilt/Image.gz` — recovery.img kernel, sha256 `03a6632d...a7f2`
  - `prebuilt/dtb` — recovery.img dtb table, sha256 `36688d6b...9a24`
  - `prebuilt/dtbo.img` — dtbo partition trimmed to table size, sha256 `6c8f7c78...28ed`
- To test the custom 4.14.357 kernel, pass `kernel_artifact_run` and flash the
  resulting recovery.

## Status

- Tree imported, CI written. **No successful recovery build or boot test yet.**
- TWRP 12.1 is the first target; 14.1 is attempted after a working 12.1 image
  exists.

## Maintainer

prabhas (`c4x64`) — built and maintained for SM-E225F (f22).

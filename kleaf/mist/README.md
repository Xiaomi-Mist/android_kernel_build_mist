# Mist vendor module adjustments

Apply the patch from the root of the staged Ravelin module tree before copying
its components into the Kleaf workspace. It targets
[xiaomi-ravelin/android_kernel_xiaomi_sm4450-modules at 23a3d2a](https://github.com/xiaomi-ravelin/android_kernel_xiaomi_sm4450-modules/tree/23a3d2ac880e7f1f8185fd86abb7a8ff94d24ec3).

```sh
git apply /path/to/build/kernel/kleaf/mist/ravelin-vendor.patch
```

The Bluetooth rules use the same Parrot perf target prefix as MiCode WLAN.
The patch grants the Mist kernel package access to the Parrot perf KGSL target
and groups the SecureMSM modules for the Mist dist install rule. It also fixes
the SecureMSM rule loads for the staged package layout.

The patch also wires MMRM and Video into the Mist build. Their module wrappers
use explicit Kbuild goals. Video uses the MMRM symbol file restored by Kleaf.

## Stock audio modules for the Mist Lineage kernel trial

The stock-kernel Lineage boot registers `ravelin-qrd-snd-card` before PAL
finishes initializing. In the source-kernel trial the ADSP and audio service
domain came up, but the machine driver stayed deferred. AGM then waited for
the sound card and audioserver waited for `IConfig/default`. The watchdog
killed system_server while AudioService was blocked in microphone mute.

The 23.2 prebuilt at `4d7c2b8628fe6f231f8c11fd86d4b4ccf8ce1850` uses this
same 35-module set from HyperOS 3. The working Lineage slot uses the
HyperOS 4 versions. Use the checksum-pinned HyperOS 4 copies together with
the current Mist Lineage userspace and stock panel configuration.

```sh
python3 build/kernel/kleaf/mist/stage-stock-audio.py \
    /path/to/HyperOS4/vendor_dlkm/lib/modules \
    /path/to/offline-candidate/prebuilts/modules \
    /path/to/kleaf-dist/kernel_aarch64_Module.symvers \
    /path/to/new-offline-candidate/modules
```

The input candidate contains its system DLKM, vendor DLKM and vendor boot
module directories, with matching load lists. The script verifies the full
candidate symbol CRC map and the vendor boot subset independently. Repack the
module metadata and affected AVB images from the output module directories.
The precise source-driver reason for deferred probing and the on-device
result of the stock-module candidate remain to be confirmed.

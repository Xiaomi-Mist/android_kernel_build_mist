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

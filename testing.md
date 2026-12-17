# Oscara Beta 7 Renaissance • Verification and known issues

**Horizonware · Private test build · AMD64**

The release ISO is `oscara-os-1.0-beta.7-amd64.iso` at 992,370,688 bytes (946.40 MiB, 0.992 GB). It is below the requested 1.2 GB target. The SHA-256 digest is

```text
946fa625951418c563851038e99be9f6eb8c8cef973d34184f77af6d05751954
```

## Performance

| Live desktop | Guest RAM assigned | Used / visible RAM | CPU busy |
| --- | ---: | ---: | ---: |
| Beta 6, BIOS optical baseline | 4 GiB | 567 / 3,921 MiB | 0.10% |
| Beta 7, BIOS optical | 4 GiB | 567 / 3,921 MiB | 0.03% |
| Beta 7, UEFI USB | 2 GiB | 484 / 1,967 MiB | 0.13% |

QEMU used two emulated CPUs, software emulation, standard VGA and no network adapter. Measurements were made inside the guest with Welcome and a terminal open. After 30 seconds to settle, the probe sampled /proc/stat twice, 30 seconds apart, counting idle and I/O wait as idle. Memory is MemTotal minus MemAvailable. The two 4 GiB samples used the same amount of memory to the nearest MiB. The release sample recorded 0.07 percentage points less CPU activity than the baseline. The differences are too small to infer a speedup or regression from single samples. They exclude host overhead. The 2 GiB run demonstrates basic live use under that guest memory limit. It does not measure a browser workload, real Wi-Fi load or gaming performance. No latency, disk speed, battery life or long-running leak test was performed.

## Verified on the release image

- Reconstruction from the verified Beta 6 image and the offline restore data reproduced the release SHA-256 byte for byte. The complete HTTP download, the stream assembled from 12 numbered parts in order and the individual part digests were checked on the local release server. It also served a partial content request. Windows Command Prompt and a remote browser download were not exercised.
- The hybrid media contains BIOS and x86-64 EFI El Torito entries, a GRUB MBR and GPT. A UEFI VM with the ISO attached as a USB drive reached Welcome, restarted to Welcome again and exited cleanly on poweroff. The restart frames showed “Restarting…”. Right Super opened Start after the reboot.
- The 4 GiB BIOS VM reached Welcome and powered off with a zero exit status. Captured frames showed “Starting Oscara…”, “Shutting down…” and “See you soon!”. A left Super tap showed Start, a second hid it and Alt+F1 opened it again. The guest reported no failed system or user units. The session sound hook exited successfully without an audio device.
- NetworkManager, wpa_supplicant and nm-applet were active. The disconnected guest showed no wireless adapter. The probe found seven module files and the five expected firmware packages. All 859 listed firmware paths were present in the compressed live filesystem. No radio hardware was available.
- The live package manifest matches the exported inventory. Its contents match the Beta 6 package list exactly. All 39 files in the Beta 7 desktop layer were byte-compared with the source, and the Start helper matched its compiled binary. The remaster retained the permissions and owners of all 47,269 original paths.
- Twelve offline tests passed. These include archive contents and failure cleanup, profile selection, handling untrusted profile text, package argument restrictions, disabled networking, escaped field parsing, Flatpak launch arguments, rejection of a changed download reference, local exit logging and SVG parsing. See tests/, tests/vm/README.md and docs/beta/evidence/beta7-live.txt in the source distribution.
- The release uses a guarded Calamares step between filesystem extraction and user creation. On the final BIOS guest the helper copied both Lite and Complete to a disposable RAM directory using the live account’s selected profile. Lite activated Potato Mode. Complete requested Full and fell back to Balanced without a render node. The full Calamares workflow with partitioning and installed first login was not run.

## Earlier test builds and fixes

- The remaster initially failed with overlapping GPT entries. Reconstructing the BIOS and EFI records without the old Apple partition map resolved that failure. Only BIOS and x86-64 UEFI are targeted.
- One heavily contended virtual boot produced a Plymouth assertion and console output. The slow-boot timer now requests hide-splash in place of forcibly quitting the daemon. Normal live boot restricts systemd output to errors. The diagnostic entries, journals and emergency paths remain available. A clean run cannot rule out timing problems on other hardware.
- A VM without an audio device timed out starting the first chime service. The revised hook checks the output, skips muted or missing devices and bounds playback. Local sound quality and whether logout happens before PipeWire stops on a particular machine are unverified.
- The previous shortcut could reopen Whisker after the second tap when the popup command arrived more than 250 ms after focus loss. An isolated Xfce test reproduced this with a 550 ms delay. The release invokes the menu directly through a small native X11 listener, without synthesizing a shortcut. Under the same delay both left and right Super alternated open and closed. Super+D did not open the menu. The profile handoff also now uses Calamares 3.3's target directory expansion.
- Headless GTK checks opened Store, Updates, Boost, Game Center, Bridge, Personalize, Sound, Folder Backup and the meter. An earlier guest displayed the Control Center, genuine no-adapter message, Personalize, Boost and Bridge. These launch checks do not establish that every interaction works. The interim image screens show the same app code as the release.

## Hardware and limitations

| Area | Evidence and remaining risk |
| --- | --- |
| Latitude E5430, Core i5-3210M, 4 GB | A target machine. The user previously reported Ventoy boot, a responsive desktop and missing wireless scans on an older build. No Beta 7 test occurred on this laptop. |
| Wireless | Offline Debian firmware for Intel, Broadcom, Realtek, Qualcomm Atheros and MediaTek is included. Real scans, password prompts, reconnection and resume need physical testing. A subset of Broadcom devices require additional firmware or drivers. See wireless.md. |
| Graphics | Standard virtual VGA tests the fallback path. Intel HD 4000, GLX effects, older GPUs, multiple displays and games have no physical validation. Full can fall back to Balanced or Potato. |
| USB and installation | The VM used direct USB emulation. Ventoy, Rufus writing, native hardware boot, fresh physical installs, encrypted disks and upgrades from an installed Beta 6 were not verified. Secure Boot is unsupported. |
| Store and updates | Real APT operations require repositories and authorization. No destructive or live package transaction was performed. Repair does not provide disk rollback. An ISO is required for Oscara release changes. |
| Bridge | Experimental. Linux is unsupported by Roblox. The pinned Flathub reference was inspected. No runtime installation, sign-in, gameplay, security approval or performance is claimed. |
| Profiles | Lite reduces visual and menu load. It has the same installed package footprint as Complete. Switching profiles resets certain preferences. |
| Recovery | File-level backups only. No automated partition repair or full-system recovery. Test backups before relying on them. |
| Live persistence | A normal live boot forgets changes. Store backups away from the live filesystem. Save logs before shutdown. |

## Recommended Beta 8 work

1. Identify the Latitude's exact Wi-Fi adapter and test cold boot, scans, password entry, resume and saved-profile reconnection. Add only licensed firmware supported by the device evidence.
2. Verify both profiles through complete installation and rollback exercises on disposable BIOS and UEFI disks. Test Ventoy separately before recommending physical installation.
3. Collect repeated idle and load samples on 2 GB and 4 GB machines, including browser use, spinning disk startup, sleep, thermal behavior and prolonged memory usage.
4. Test sound and splash transitions under interrupted and delayed boots. Record GPU fallback behavior on Intel HD 4000.
5. Review Debian updates, release signing and reproducibility. Validate Flatpak isolation and supported launchers on a dedicated test system before making any stronger compatibility claims.

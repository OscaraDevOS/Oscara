# Oscara OS 1.0 Beta 8.1 • Aquamarine

Horizonware · Private live preview for 64-bit PCs

## Try the update

Keep the original Beta 8 image. Check the download against SHA256SUMS using `sha256sum -c SHA256SUMS` on Linux or `Get-FileHash .\oscara-os-1.0-beta.8.1-amd64.iso -Algorithm SHA256` in Windows PowerShell. The smaller parts come with reconstruct-windows.txt.

Use a virtual machine with 4 GiB RAM, two CPUs and an audio device. For a USB test, copy the verified ISO to the data partition of an existing Ventoy drive. Boot with Secure Boot off and choose **Try Oscara OS**. The live session leaves an existing installation and its panel preferences alone. It does not upgrade an installed system. Keep a backup of your work before installing or replacing an OS.

## What changed

- Next to the clock, the notification bell opens Xfce's notification menu with Do Not Disturb and notification settings. Xfce controls history. Enable recording only if you want to keep local notification content.
- NetworkManager shows the network state. Use its menu to select a network. The Devices and Drivers window also has a Wi-Fi shortcut to Oscara's scanner. Radio availability, signal and networks depend on the hardware. No wireless firmware changes are included.
- The speaker controls volume. Xfce Power Manager supplies power information when supported. Click the devices button to inspect PCI IDs, USB devices and kernel driver names. Use Refresh after connecting or removing a device. A device without a bound driver can be normal, especially for system bridges. This window does not install drivers.
- The Plymouth splash animates a wave of seven droplets below the approved orb. Press Esc for diagnostics. Basic graphics and recovery boot deliberately skip the splash.
- Rising bells play when the graphical session starts and a descending melody plays after confirming **Start → Shut Down → Shut Down** or **Restart**. Cancel leaves the session running. Other options opens the regular Xfce session dialog. The chime finishes before Xfce receives the power request, with a three-second time limit. Session sounds respect mute and the Lite profile. Use **Personalize → Session chimes** to switch them on or off. Early startup before login, abrupt power loss and some shutdown paths can be silent.
- Open **Oscara System Information** in Start or type `fastfetch` in a terminal. The color logo is sampled from the same sun-and-hills PNG as the Start button. A true-color terminal at least 95 columns wide works best. A personal Fastfetch configuration takes priority over system defaults.

## Build and dependencies

Use `./scripts/build-iso --version 1.0-beta.8.1` with Docker, BuildKit and access to Debian 13 repositories. The preview ISO was produced incrementally from verified Beta 8. A fresh Docker build was not run and Debian package versions may change.

Two packages were added from the signed Debian trixie package index. Both compressed package hashes were verified. Debian provides the license notices under /usr/share/doc/fastfetch/copyright and /usr/share/doc/libyyjson0/copyright. The project uses the existing Xfce, GTK 3, NetworkManager, PipeWire and Plymouth components. No new resident daemon was added.

| Package | Version | SHA-256 |
| --- | --- | --- |
| fastfetch | 2.40.4+dfsg-1 | bcb27d235d2a44b18a44345b5667d382d945891fd3d1b53b1d8bc4e003c32f44 |
| libyyjson0 | 0.10.0+ds-1+b1 | 37980c1c76344e0af7ffeac2a3ed65db2e1a7e5de3a050225498e77935cf367e |

## Verification

The ISO has a GRUB hybrid layout with BIOS and UEFI boot entries. Hardware trials, Ventoy, UEFI boot, a full installation, battery status, physical wireless scanning and the Latitude E5430 speakers remain unverified in this build.

The preview is 993,632,256 bytes. SHA-256 for the complete ISO is

```text
4d0ee5db3736d979b09ecaac9988595a41cfb5923e5f75a89f95b01d3610b4f8
```

All 21 offline tests passed.

### Recover the same ISO from the previous release

The downloadable source bundle includes an offline-restore directory. On Debian 13 amd64 use Bash, Python 3, xdelta3, xz-utils and squashfs-tools 4.6.1. Keep the verified Beta 8 ISO and about 5 GB of free working space. Supply a fresh output path on a filesystem that supports Unix permissions and symlinks.

```sh
bash offline-restore/restore.sh /path/to/oscara-os-1.0-beta.8-amd64.iso ./oscara-os-1.0-beta.8.1-amd64.iso
sha256sum -c offline-restore/SHA256SUMS
```

The recovery procedure was tested on the preceding candidate. For this revision the archive manifest and sector layout were checked separately. Verify the rebuilt ISO before using it. The download server's complete file and 12-part transfer also matched it. Windows reconstruction has not been run on Windows.

### Power and audio limitations

Before the Start menu change, one immediate systemctl poweroff test ended silently. Another test that ran for longer played both melodies. Oscara now stops the session sound service from the confirmation dialog while audio is available. The systemd fallback is still best effort when another program initiates poweroff. Forced power loss cannot play a chime. Other options retains the regular Xfce paths.

Desktop sound effects require an unmuted PipeWire sink. Check Personalize and the speaker icon first. Shutdown does not wait indefinitely for an unavailable audio device.

### Final live test

The final ISO booted in a disconnected BIOS QEMU guest with two virtual CPUs, 4 GiB of RAM and an emulated Intel HDA output. The 30-second idle sample measured 0.17% busy CPU and 566 MiB used out of 3,921 MiB visible. These are emulated figures. The guest reported no failed system units. PipeWire reported an RTKit scheduling warning.

- The bell opened the notification menu with Do Not Disturb, the log and settings. The panel displayed disconnected status. Xfce's notification server answered the D-Bus probe.
- Fastfetch showed the sun-and-hills logo and hardware details. The device window listed virtual PCI and USB devices and their kernel drivers.
- The Super key, Alt+F1 and Lite and Complete profile handoffs passed.
- The test selected Shut Down in Start, then confirmed it with Alt+S. The guest powered off with exit status 0. The capture included three different startup wave frames and eight different shutdown frames. The HDA recording contained all five rising notes and four descending notes. Emulation can affect timing, and actual speaker quality remains untested.
- Restart, hardware power button behavior and systemctl poweroff were not retested after the final menu change.

See docs/beta/evidence/beta81-live.txt in the source bundle for the measurements and checks.

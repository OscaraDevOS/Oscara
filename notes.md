# Oscara OS Beta 8 • Aquamarine
Horizonware · Private desktop preview · AMD64

## Try the live desktop

Keep your working Beta 7 image. Check the Beta 8 ISO with `sha256sum -c SHA256SUMS` on Linux or `Get-FileHash .\oscara-os-1.0-beta.8-amd64.iso -Algorithm SHA256` in Windows PowerShell. The checksum for this unsigned test image is

```text
1ae444248cb53de221c3d45b3161fa9a42a845a951436e7bc0c9c9e1ecfa11c0
```

The complete file is 992,366,592 bytes. If using the split download, follow reconstruct-windows.txt and verify the completed ISO. The checksum applies to the ISO, not to the individual pieces.

Start with a VM with no internal disks attached, two CPUs and 4 GiB RAM. For a physical trial you can copy the ISO onto an existing Ventoy data partition. A dedicated USB imaged with Rufus in DD mode will erase the selected USB. Keep backups and check the device first. The preview lacks Secure Boot signing. Choose **Try Oscara OS**. Avoid running the installer on a machine with important data. Changes in a normal live session disappear at shutdown.

Close Welcome. Click the sun orb or tap Super to open Start. Select Computer to open Libraries. Open Control Panel from Start to see the hillside in System Settings. For a view like the reference, place Libraries near the upper left and Settings near the lower right. Window placement and overlap are under your control. The desktop screenshot shows actual GTK and Xfce windows arranged in an isolated 1672 × 941 test session. Different resolutions, themes and graphics drivers can affect sizing, transparency and layout.

## Changes

The Aquamarine layer retains the approved orb, Lagoon wallpaper, native Xfce session, accessibility settings, recovery tools and package inventory. It adds two-column Start with program search, personal folders and the Xfce shutdown dialog. The panel has launch buttons, volume, network status, date, time and Show Desktop. The light and dark frame assets use custom gradients and separate caption buttons. Low effects keeps the simpler frame. Aquamarine utilities currently use a light surface even under the dark theme. Most glass effects use static highlights, without blurred backgrounds. Single-screen first login seeds desktop shortcuts without overwriting saved layouts. Xfce can ask you to trust new launchers.

| App | What you can do |
| --- | --- |
| Files | Open Libraries, common folders, trash and devices. Thunar handles the underlying file operations. |
| Paint | Draw in color, resize the brush, undo six strokes, clear and export a 720 × 400 PNG. Save before closing. Image import, layers and autosave are unavailable. |
| Photos | Select a group of local photos, step through them and play a four-second slideshow. The default images are Oscara wallpapers. |
| Media | Queue and remove files. Double-click an item to start playback there using Parole. |
| Notes | Open a UTF-8 text file and save a note under a chosen name. The preview limits imports to 4 MiB. |
| Recorder | Capture mono WAV through PipeWire, stop, save and play. Look under Music/Recordings. Use Stop before quitting. |
| Care | Refresh memory, storage, graphics and temperature readings. Open network diagnostics, recovery or package updates. |
| Connect | Browse mounted volumes in Thunar and open Computer to mount drives. No phone pairing or wireless sync. |

The revised Settings window has eight main shortcuts. Search exposes additional entries, including keyboard, mouse, package updates and recovery. **All settings** opens Xfce's native settings manager. File and settings navigation arrows open related destinations rather than maintaining a history stack.

## Scope and testing

This preview focuses on desktop design and applications. It retains Beta 7 wireless firmware and Bridge. No extra packages were added to the live system. See docs/beta/renaissance/dependencies.md and wireless.md for inherited component licenses and adapter limits. The Beta 7 recovery and performance results in those documents belong to Beta 7.

The project uses the existing GTK 3, Python 3, GIO, GdkPixbuf, X11, XInput2, PipeWire, Parole, Thunar and Xfce components. The SVG icons, foliage and landscape in config/aquamarine are new Oscara artwork. The build hook renders caption graphics with librsvg via GdkPixbuf. No Windows system files are required.

Use `./scripts/build-iso --version 1.0-beta.8` on a Linux Docker host with BuildKit and signed Debian repository access. The supplied preview was assembled incrementally from the previous verified filesystem and the new layer. A fresh Docker build may fetch different packages and has not been exercised end to end. Run `/usr/bin/python3 -B -m unittest discover -s tests -v` for offline tests. In a disposable Xfce test session, run `/usr/bin/python3 -B tests/ui_aquamarine.py /path/to/staged-root` to exercise the GTK controls. See tests/vm/README.md for the disconnected live VM recipe.

No physical hardware, Ventoy, UEFI boot, complete installation, microphone capture, real audio/video playback, device hotplug or long-duration performance testing has been performed for this preview. The Dell Latitude E5430 wireless issue remains unverified.

## Preview results

- All 16 offline tests passed. Eight additional GTK checks covered Notes file operations, Paint undo and export, Photos navigation, the Media queue with a mock player, Care and Connect refresh, and filtering in Libraries and Settings.
- The ISO booted to Welcome in a BIOS QEMU VM using software emulation, two virtual CPUs and 4 GiB RAM, with no network or writable disk attached. A 30-second idle sample measured 0.28% busy CPU and 561 MiB used out of 3,921 MiB visible to the guest. This single run cannot predict performance on the Latitude.
- Screenshot checks confirmed that left Super opened and closed Start and Alt+F1 opened it. The live desktop can place Trash first. The reference arrangement is optional and the two windows do not launch automatically.
- Both Lite and Complete profile handoffs passed in disposable storage. The guest reported no failed system units and powered off successfully. Restart was not retested.
- The full ISO and the concatenated 12 parts served locally matched the build checksum. Reconstruction on Windows itself remains untested.

See docs/beta/evidence/beta8-live.txt in the source archive for test output.

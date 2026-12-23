# Building Oscara Beta 9I

The build reuses the SHA-256 verified Beta 8E live image. Use an ordinary account on Debian 13 with Bash, Python 3, python3-gi, gir1.2-gdkpixbuf-2.0, librsvg2-common, squashfs-tools, dpkg and xorriso. Allow at least 6 GB of working space on a Linux filesystem. The output directory must be new.

```sh
./scripts/remaster-beta9i /path/to/oscara-os-1.0-beta.8.1-amd64.iso output
cd output
sha256sum -c SHA256SUMS
```

The script checks the input before extracting it, applies the desktop overlay, checks ownership and modes, and rebuilds the BIOS and UEFI boot records. Build timestamps and identifiers can change the final digest. Use the published checksum only for the distributed ISO.

For the published build, temporary storage was limited. After reading the filesystem and boot files, the build kept the first 32 KiB of its temporary input copy for GRUB MBR extraction. The regular script reads those same sectors directly from the intact input image.

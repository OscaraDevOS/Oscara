# Oscara OS Beta 8.1 Aquamarine • Horizonware

This private download contains the original verified amd64 ISO in 12 numbered pieces. The complete ISO is 993,632,256 bytes. Do not boot an individual part.

![Oscara Beta 8.1 desktop](drivers.jpg)

[Release notes](notes.md) · [Source and recovery kit](oscara-beta81-source.tar.gz) · [Start sound](in.wav) · [Shutdown sound](out.wav)

## Windows

1. Download the ZIP and use Extract All. Keep all the files in one folder on a local disk. Allow 3.5 GB free for the ZIP, the extracted parts and the finished ISO.
2. Double-click Reassemble-Oscara.cmd. It joins the parts locally, checks SHA-256 and leaves the ISO in the same folder. No administrator access or network connection is needed.
3. If you prefer to join the files manually, open the extracted folder, type cmd into the address bar and press Enter. Run the two commands below. Use a folder without an existing output ISO.

```bat
copy /b oscara-os-1.0-beta.8.1-amd64.iso.part01+oscara-os-1.0-beta.8.1-amd64.iso.part02+oscara-os-1.0-beta.8.1-amd64.iso.part03+oscara-os-1.0-beta.8.1-amd64.iso.part04+oscara-os-1.0-beta.8.1-amd64.iso.part05+oscara-os-1.0-beta.8.1-amd64.iso.part06+oscara-os-1.0-beta.8.1-amd64.iso.part07+oscara-os-1.0-beta.8.1-amd64.iso.part08+oscara-os-1.0-beta.8.1-amd64.iso.part09+oscara-os-1.0-beta.8.1-amd64.iso.part10+oscara-os-1.0-beta.8.1-amd64.iso.part11+oscara-os-1.0-beta.8.1-amd64.iso.part12 oscara-os-1.0-beta.8.1-amd64.iso
certutil -hashfile oscara-os-1.0-beta.8.1-amd64.iso SHA256
```

## Linux

In the extracted folder, with no existing output ISO, run

```sh
sha256sum -c PARTS.sha256 && cat oscara-os-1.0-beta.8.1-amd64.iso.part* > oscara-os-1.0-beta.8.1-amd64.iso && sha256sum -c SHA256SUMS
```

## Check before boot

Expected SHA-256

```text
4d0ee5db3736d979b09ecaac9988595a41cfb5923e5f75a89f95b01d3610b4f8
```

Use only a matching ISO. Copy it to the data partition of an existing Ventoy drive or use Rufus to image a spare USB drive. Writing with Rufus erases the selected USB. Try the live desktop first with Secure Boot off. See [notes.md](notes.md) for details.

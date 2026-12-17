# Wireless support in Oscara Private Beta 7

Open **Control Center → Network**, or choose **Network Connections** on the Welcome screen. **Scan again** asks NetworkManager to rescan each managed wireless interface. The list shows the name, advertised security, signal strength, and interface. “Connected” comes from the access point NetworkManager marks active.

Choose a network to connect. For a new secured network, enter the password in the local NetworkManager prompt. Close that window to refresh the list. The taskbar network applet also provides a graphical password prompt and a **Connect to Hidden Wi-Fi Network** action. Open **Saved connections** to edit a profile, configure enterprise authentication, or change its automatic connection setting. A nonpersistent live USB keeps those changes in memory for the current boot.

## What ships on the ISO

Oscara retains Beta 6’s Debian 6.12.118 kernel, NetworkManager 1.52.1, wpa_supplicant and Xfce panel applet. The live filesystem contains the following Debian firmware packages, all at version **20250410-2**. Firmware is loaded locally when a supported device needs it.

| Package | Examples of supported driver families and files |
| --- | --- |
| firmware-iwlwifi | Intel iwlwifi, including the 6000, 6000g2a, 6000g2b and 2030 firmware files used by several older Intel cards |
| firmware-brcm80211 | Broadcom brcmsmac and brcmfmac, including bcm43xx microcode and chipset-specific firmware under brcm/ |
| firmware-realtek | Realtek rtlwifi, rtw88 and rtw89 firmware for supported PCIe and USB devices |
| firmware-atheros | Qualcomm Atheros ath9k_htc, ath10k, ath11k and ath12k firmware, subject to the kernel’s device support |
| firmware-mediatek | MediaTek firmware for supported mt76-family devices, including MT7921 |

The inventory contains 180 Intel, 132 Broadcom, 144 Realtek, 284 Qualcomm Atheros, and 119 MediaTek file paths. These include firmware, calibration data, and aliases.

Debian’s signed package indexes and each downloaded package digest were checked before assembly. The original package copyright notices are on the ISO under `/usr/share/doc/<package>/copyright`. Use `dpkg -L firmware-iwlwifi` or another package name to see its full file list. The accompanying [firmware file list](firmware-files.txt) enumerates the files present under the firmware directory for each of the five packages. The image also includes **iw**, **rfkill**, and **wireless-regdb**, including signed regulatory databases. APT uses Debian’s main and non-free-firmware components for subsequent updates.

## If nearby networks are missing

1. Open **Network → Details**. On the E5430, check the wireless hardware switch and the BIOS wireless setting. A hardware block must be cleared on the laptop. The panel offers **Turn on Wi-Fi** for a software-disabled radio.
2. If the panel reports no adapter, note the PCI vendor and device ID and bound driver shown under **Details**. For a USB adapter, record its model and USB ID if available.
3. In a terminal, run the following commands for the current live session. The last command shows driver and firmware messages in the kernel journal.

```sh
nmcli device status
nmcli radio
/usr/sbin/rfkill list
/usr/sbin/iw dev
systemctl status NetworkManager
sudo journalctl -b -k | grep -Ei 'firmware|iwlwifi|brcm|b43|ath|rtw|rtl|mt76|mt79'
```

The E5430 model alone does not identify the installed radio. Some Broadcom adapters need separately licensed b43 microcode or the proprietary wl driver. Those components are outside this release. Some devices also require board-specific calibration files or a newer kernel. The five packages give broad coverage, and individual PCI or USB IDs still matter.

Beta 5 contained wireless kernel modules, NetworkManager, its applet and wpa_supplicant, but only the firmware-linux-free package. Its Network shortcut opened the saved-profile editor. Both gaps could affect the reported experience. The exact cause on the tested Latitude remains unconfirmed.

## Beta 7 evidence and next test

The package inventory is unchanged for the five wireless firmware families. The private build reuses the Beta 6 firmware inventory. The VM has no radio, so no physical RF scan, password, suspend or saved-profile reconnection has been certified. The desktop does not invent results. Unbound USB devices may require a separate USB inventory. NetworkManager's global networking switch is independent of its Wi-Fi radio switch.

On the Latitude E5430, check both switches first. In Network → Details record the PCI vendor and device IDs, driver, rfkill output and service state. Try a known 2.4 GHz network and then a supported 5 GHz network. Disconnect and reconnect, then suspend and resume. Verify the route with `ip route` and test local network access. Do not include Wi-Fi passwords or full network lists in a report. Check the kernel journal for the exact filename of a missing firmware blob. The public marketing model cannot identify the installed radio.

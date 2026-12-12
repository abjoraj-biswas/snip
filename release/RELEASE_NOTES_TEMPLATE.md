<!--
  Release notes template. `node scripts/bump-version.mjs <version>` copies it to
  release/RELEASE_NOTES_v<version>.md with {{VERSION}} filled in. Replace every other {{...}}
  and delete this comment: `bump-version.mjs --check v<version>` (run by the release
  workflow) refuses notes that still contain {{. Keep the "<!-- checksums -->" line: the
  release workflow puts the checksums there.
-->
**{{ONE SENTENCE: THE MAIN CHANGE.}}**

## What's new

- **{{Change}}.** {{What it means for the user.}}

The full list is in the [changelog](https://github.com/abjoraj-biswas/snip/blob/v{{VERSION}}/CHANGELOG.md).

## Downloads

| For | File |
|---|---|
| **Chrome** (version 111 or newer) | [Snip-Chrome-extension-v{{VERSION}}.zip](https://github.com/abjoraj-biswas/snip/releases/download/v{{VERSION}}/Snip-Chrome-extension-v{{VERSION}}.zip) |
| **Mac** with Apple chip (M1 or newer) | [Snip-macOS-v{{VERSION}}.zip](https://github.com/abjoraj-biswas/snip/releases/download/v{{VERSION}}/Snip-macOS-v{{VERSION}}.zip) |
| **Windows** 10 and 11, installer (recommended) | [Snip-Setup-v{{VERSION}}.exe](https://github.com/abjoraj-biswas/snip/releases/download/v{{VERSION}}/Snip-Setup-v{{VERSION}}.exe) |
| **Windows** 10 and 11, without installing | [Snip-Windows-portable-v{{VERSION}}.zip](https://github.com/abjoraj-biswas/snip/releases/download/v{{VERSION}}/Snip-Windows-portable-v{{VERSION}}.zip) |

All downloads, and help with installing, are also on the website: <https://getsnip.pages.dev/>

There's no download for Macs with an Intel chip. You can [build the app yourself](https://github.com/abjoraj-biswas/snip#build-the-app) on one.

## Opening Snip on a Mac for the first time
Snip isn't notarized by Apple yet, so macOS shows **"Snip" Not Opened** the first time. Snip is free and open source, and you can check the download against the SHA-256 checksums below. To open it:

**macOS 15 (Sequoia) and newer**
1. Unzip the download and drag **Snip.app** into **Applications**.
2. Open Snip once. When the warning appears, click **Done** (not Move to Bin).
3. Open **System Settings → Privacy & Security**, scroll down to the message about Snip, and click **Open Anyway**.
4. Enter your Mac password, then click **Open**.

**macOS 14 (Sonoma) and older**
Right-click **Snip.app** → **Open** → **Open**.

You only need to do this once; after that Snip opens normally.

**Advanced (Terminal):** if you prefer, run this once after moving Snip to Applications:
```
xattr -dr com.apple.quarantine /Applications/Snip.app
```

Don't turn off Gatekeeper for your whole Mac. These steps only allow Snip.

## Install

### Chrome
1. Download the zip and unzip it into a folder you'll keep. Chrome runs Snip from that folder.
2. Open `chrome://extensions` and turn on **Developer mode** (top right).
3. Click **Load unpacked** and choose the folder.
4. Click the puzzle piece in the toolbar and pin **Snip**.

### Mac
1. Download the zip, open it, and drag **Snip** into **Applications**.
2. Open Snip. macOS stops it the first time, because the app isn't registered with Apple. Close the message.
3. Go to **System Settings → Privacy & Security**, scroll down and click **Open Anyway**. On macOS 14 or older you can also right-click Snip and choose **Open**.
4. Click the power button and enter your Mac password.

### Windows
1. Run **Snip-Setup-v{{VERSION}}.exe**. If Windows says *"Windows protected your PC"*, click **More info → Run anyway**. It says this because the installer isn't signed.
2. Open Snip, click **Yes** when Windows asks for permission, and click the power button.

**If Windows Defender steps in:** Snip blocks ads by editing a Windows file called *hosts*, and Defender may report that as `HostsFileHijack` and undo it. To allow it, open **Windows Security → Virus & threat protection → Protection history**, choose the item about the hosts file, and click **Actions → Allow on device**. Then turn protection on again.

**Portable version:** unzip it and run `Snip.exe`. Before you delete the folder, turn off protection and **Start with Windows** in Snip.

## Upgrading

Your settings and statistics stay. In the app (**Settings → Updates**) and in Chrome (the
**About** tab), click **Update now** when Snip tells you about the new version.
{{ANYTHING DIFFERENT THIS TIME, OR DELETE THIS LINE}}

## Known limitations
- **YouTube may make you wait.** Some videos show a black screen for a while (7 to 35 seconds in our tests) before they start, without an ad. YouTube's servers do this, so Snip can't prevent it. Ads can also come back when YouTube changes its site, until Snip is updated.
- **Ads from the same address as the content.** The app blocks whole addresses, so it can't remove ads that YouTube, Facebook or Instagram send from their own. For YouTube, use the Chrome extension.
- **Secure DNS and VPNs** can go around the app's blocking. If ads still show up, check your browser's "Secure DNS" setting, iCloud Private Relay and your VPN.
- **The apps aren't signed,** which is why Mac and Windows warn you the first time.
- **The Windows app is new.** It's tested automatically, but has hardly been used on real PCs. Please [report](https://github.com/abjoraj-biswas/snip/issues) anything that doesn't work.

## Checksums
To check that a download is complete and unchanged, compare its SHA-256 checksum with this list (also in `SHA256SUMS.txt`). On a Mac, run `shasum -a 256 <file>`. On Windows, run
`Get-FileHash <file>` in PowerShell.

<!-- checksums -->

**Website:** [getsnip.pages.dev](https://getsnip.pages.dev/) · **Help and full guide:** [github.com/abjoraj-biswas/snip](https://github.com/abjoraj-biswas/snip#readme)

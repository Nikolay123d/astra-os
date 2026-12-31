# Installation, checksums and safe updates

Astra OS is experimental. Use a test profile and keep a backup. Obtain packages through the [official site](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) or the release links in the README. Review the [user agreement](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html).

## Ubuntu 24.04 amd64

1. Download the RC8 .deb and its SHA-256 file from the [release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc8).
2. In your downloads folder, verify the package. The GitHub filename is sanitized to include dots; the website filename contains a tilde. Both have this SHA-256:

```bash
sha256sum 'astra-os_1.1.0.rc8_amd64.deb'
# expected: cd164de4d6cf9551b66632b03d7c3dd199e4a98a0f7a11c3265455708e568e06
sudo apt install './astra-os_1.1.0.rc8_amd64.deb'
```

If you downloaded from the website instead, substitute `astra-os_1.1.0~rc8_amd64.deb` in both commands. Ubuntu Universe and a functioning system keyring may be needed. The test target was Ubuntu 24.04 amd64. Other distributions are not certified.

Open Astra OS from the applications menu. Choose the local model download (Qwen3 1.7B Q8, about 1.83 GB), select an existing compatible GGUF model, or explicitly select an optional API provider. Local inference needs no cloud key. Internet access is needed for downloads, websites and cloud services.

## Windows x64

Download the [Windows x64 RC12.5 prerelease](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc12.5). Save [the installer](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.5/AstraOS-1.1.1-rc12.5-Windows-x64.exe) and [SHA256SUMS.txt](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.5/SHA256SUMS.txt) in the same folder. Open PowerShell in that folder and verify the exact filename and digest before running the installer.

```powershell
$ErrorActionPreference = 'Stop'
$file = 'AstraOS-1.1.1-rc12.5-Windows-x64.exe'
$entries = @(Get-Content -LiteralPath '.\SHA256SUMS.txt' | Where-Object {
    $_ -match ('^[a-fA-F0-9]{64}\s+\*?' + [regex]::Escape($file) + '$')
})
if ($entries.Count -ne 1) { throw 'Expected one checksum for this installer' }
$actual = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
if ($actual -ne $entries[0].Substring(0,64)) { throw 'SHA-256 mismatch' }
Write-Output 'Installer SHA-256 verified'
```

Only run a matching file from the official release. Review Windows prompts and the optional components before proceeding. Leave operating system protections enabled. For offline installation of the optional chess engine, place the [chess archive](https://github.com/Nikolay123d/nikolaj-dev-landing/releases/download/v1.1.0-windows-beta/AstraOS-1.1.0-Chess.zip) beside the installer. Its pinned checksum is in the [Windows build instructions](../windows/BUILD_INSTRUCTIONS.md).

For a source build, download [the Windows source package](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc12.5/AstraOS-1.1.1-rc12.5-Windows-Source.zip) and check it against the same checksum list. The [RC12.3 installer](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc12.3) supplies build dependencies. You do not need to install RC12.3 before running RC12.5.

## Updating

- Close Astra. Back up the current application/profile and its system keyring before an update. Linux profile is normally under `~/.local/share/astra-os`; do not delete the live profile.
- Download the intended release and verify its hash. Never install a package solely because it is called “latest”.
- Preserve your backup; if an update fails, restore the previous tested package and profile as appropriate.
- Test conversation, model connectivity, voice permission and memory before trusting important data.

## Source and reproducibility

The public Linux RC8 source archive is in the release assets. Its SHA-256 is `ea8119b4c8f0224d8723afae32f6191cbcf1d92f9b6baadde7c933e361d265fe`. Keep this exact archive, package and their sidecars for a reproducibility check. The prior [RC4 release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc4) included a source archive from which a prior package rebuild matched the published RC4 package hash exactly; that fact is not itself proof of RC8 reproducibility.

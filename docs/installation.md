# Installation, checksums and safe updates

Astra OS is experimental. Use a test profile and keep a backup. Obtain packages through the [official site](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) or the release links in the README. Review the [user agreement](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html).

## Ubuntu 24.04 amd64

1. Download the RC18 .deb and its SHA-256 file from the [release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc18).
2. In your downloads folder, verify the package. The GitHub filename is sanitized to include dots; the website filename contains a tilde. Both have this SHA-256:

```bash
sha256sum 'astra-os_1.1.0.rc18_amd64.deb'
# expected: 7de6ad27c4d6c7754cebddc6082fd00e9cc360630b2004b9867a0eb8e0f6ced5
sudo apt install './astra-os_1.1.0.rc18_amd64.deb'
```

If you downloaded from the website instead, substitute `astra-os_1.1.0~rc18_amd64.deb` in both commands. Ubuntu Universe and a functioning system keyring may be needed. The test target was Ubuntu 24.04 amd64. Other distributions are not certified.

The installed RC18 package also allows a session-only command mode without a model or API key. Open Astra OS from the applications menu. Choose the local model download (Qwen3 1.7B Q8, about 1.83 GB), select an existing compatible GGUF model, or explicitly select an optional API provider. Local inference needs no cloud key. Internet access is needed for downloads, websites and cloud services.

## Windows x64

[Windows 1.1.1 RC2](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc2) is an optional unsigned noncommercial test build (Silero CC BY-NC 4.0, 362,138,905 bytes, SHA-256 `c77f555226ee19f22bbbd1335addd29cfc3015c4bb9fa61f337736cf88338162`); read its limitations. The existing beta remains the primary website download. [RC1](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc1) is archived. The current RC2 assets and SHA list were independently checked; the EXE was not executed in Linux.

Download the beta EXE and checksum from the [release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-windows-beta).

```powershell
Get-FileHash -Algorithm SHA256 .\AstraOS-1.1.0-Windows-x64.exe
# expected: 59b80bf449398298ba0035ef27c8c4a25eb7f8f68253e57eb6bbec66f29566d9
```

Only run a matching file from the official source. Review installer prompts and the optional chess package; Windows AV/OS decisions should not be bypassed. For offline chess installation, the original release has the optional ZIP and its checksum. Windows installation is not revalidated by the Linux RC4 test report.

## Updating

- Close Astra. Back up the current application/profile and its system keyring before an update. Linux profile is normally under `~/.local/share/astra-os`; do not delete the live profile.
- Download the intended release and verify its hash. Never install a package solely because it is called “latest”.
- Preserve your backup; if an update fails, restore the previous tested package and profile as appropriate.
- Test conversation, model connectivity, voice permission and memory before trusting important data.

## Source and reproducibility

The public Linux RC18 source archive (81,574,010 bytes) is in the release assets; both source and DEB were downloaded directly from the live public website and matched the release and checksum sidecars. Its SHA-256 is `e311bd82358cd054e5a87034ca7936a1823bfd2f252a8f781cdaa1f40358a7f5`. Keep this exact archive, package and their sidecars for a reproducibility check. The prior [RC4 release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc4) included a source archive from which a prior package rebuild matched the published RC4 package hash exactly; that fact is not itself proof of RC18 reproducibility.

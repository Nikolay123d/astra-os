# Installation, checksums and safe updates

Astra OS is experimental. Use a test profile and keep a backup. Obtain packages through the [official site](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) or the release links in the README. Review the [user agreement](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html).

## Ubuntu 24.04 amd64

1. Download the RC19 .deb and its SHA-256 file from the [release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc19).
2. In your downloads folder, verify the package. The GitHub filename is sanitized to include dots; the website filename contains a tilde. Both have this SHA-256:

```bash
sha256sum 'astra-os_1.1.0.rc19_amd64.deb'
# expected: d8a4207768b41b4d0130fa36efe4d8882af150d61352e459757d3e5c4d5cc44b
sudo apt install './astra-os_1.1.0.rc19_amd64.deb'
```

If you downloaded from the website instead, substitute `astra-os_1.1.0~rc19_amd64.deb` in both commands. Ubuntu Universe and a functioning system keyring may be needed. The test target was Ubuntu 24.04 amd64. Other distributions are not certified.

The installed RC19 package also allows a session-only command mode without a model or API key. Open Astra OS from the applications menu. Choose the local model download (Qwen3 1.7B Q8, about 1.83 GB), select an existing compatible GGUF model, or explicitly select an optional API provider. Local inference needs no cloud key. Internet access is needed for downloads, websites and cloud services.

## Windows x64

[Windows 1.1.1 RC5](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc5) is the featured **experimental**, unsigned noncommercial preview (Silero CC BY-NC 4.0 in the bundled notice; upstream historical BY-NC-SA wording requires licensing review). All 14 listed asset checksums and both ZIPs were independently verified; the EXE was not executed in Linux. Publisher-reported RC5 checks: Vosk synthetic WAV 45/45, pace/noise fixtures 37/37, GigaAM exact recognition 7/8 (one miss), median 798 ms with first 8556 ms; live listener accepted synthetic PCM instead of WinMM. The RC5 `--verify` run checked installer streams (77.09 s, exit 0), not clean installation. Physical microphone, ordinary browser control in RC5, actual clean Windows installation, OS DPI, cloud and long-session stability remain unverified. Earlier [RC2](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc2) and [RC1](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc1) remain available for experimental rollback/archive. RC4 was withdrawn; it is not a public offering.

RC5 installer: `AstraOS-1.1.1-rc5-Windows-x64.exe`, 366,826,545 bytes, SHA-256 `6b76b30cff02718211af362e34dd750e15869b75297041bdb4463892ff27742a`. The existing beta can still be selected in the rollback disclosure. Verify whichever exact file you choose.

[Windows 1.1.1 RC2](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc2) is an optional unsigned noncommercial test build (Silero CC BY-NC 4.0, 362,138,905 bytes, SHA-256 `c77f555226ee19f22bbbd1335addd29cfc3015c4bb9fa61f337736cf88338162`); read its limitations. The existing beta remains in the website rollback disclosure. [RC1](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc1) is archived. The current RC2 assets and SHA list were independently checked; the EXE was not executed in Linux.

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

The public Linux RC19 source archive (82,365,771 bytes) and exact Debian package (65,304,336 bytes) are in the release assets; the checksums correspond to the accepted build and official mirror. Source SHA-256: `3c48b2251f31bff73a91b3604e01f0fe0d368015088695db17fecc9eb3745ed1`. Keep [RC18](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc18) available for rollback. Keep this exact archive, package and their sidecars for a reproducibility check. The prior [RC4 release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc4) included a source archive from which a prior package rebuild matched the published RC4 package hash exactly; that fact is not itself proof of RC19 reproducibility.

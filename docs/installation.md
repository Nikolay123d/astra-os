# Installation, checksums and safe updates

Astra OS is experimental. Use a test profile and keep a backup. Obtain packages through the [official site](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) or the release links in the README. Review the [user agreement](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html).

## Ubuntu 24.04 amd64

1. Download the RC6 .deb and its SHA-256 file from the [release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc6).
2. In your downloads folder, verify the package. The GitHub filename is sanitized to include dots; the website filename contains a tilde. Both have this SHA-256:

```bash
sha256sum 'astra-os_1.1.0.rc6_amd64.deb'
# expected: 3974ff053b1cb8f46765fb3e424c23f1f9137309a4e806007eb40e72194f06c0
sudo apt install './astra-os_1.1.0.rc6_amd64.deb'
```

If you downloaded from the website instead, substitute `astra-os_1.1.0~rc6_amd64.deb` in both commands. Ubuntu Universe and a functioning system keyring may be needed. The test target was Ubuntu 24.04 amd64. Other distributions are not certified.

Open Astra OS from the applications menu. Choose the local model download (Qwen3 1.7B Q8, about 1.83 GB), select an existing compatible GGUF model, or explicitly select an optional API provider. Local inference needs no cloud key. Internet access is needed for downloads, websites and cloud services.

## Windows x64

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

The public Linux RC6 source archive is in the release assets. Its SHA-256 is `80dc071cd803b21d7228c764eca2225901ed7adf5b40c5e4ce383448dc19e61e`. Keep this exact archive, package and their sidecars for a reproducibility check. The prior [RC4 release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc4) included a source archive from which a prior package rebuild matched the published RC4 package hash exactly; that fact is not itself proof of RC6 reproducibility.

# Installation, checksums and safe updates

Astra OS is experimental. Use a test profile and keep a backup. Obtain packages through the [official site](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/) or the release links in the README. Review the [user agreement](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/terms.html).

## Ubuntu 24.04 amd64

1. Download the RC20 .deb and its SHA-256 file from the [release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc20).
2. In your downloads folder, verify the package. The GitHub filename is sanitized to include dots; the website filename contains a tilde. Both have this SHA-256:

```bash
sha256sum 'astra-os_1.1.0.rc20_amd64.deb'
# expected: f0e65846512ab70cb577b56cd13472ce4a60e8a004374ec1ea0498712cfbab09
sudo apt install './astra-os_1.1.0.rc20_amd64.deb'
```

If you downloaded from the website instead, substitute `astra-os_1.1.0~rc20_amd64.deb` in both commands. Ubuntu Universe and a functioning system keyring may be needed. The test target was Ubuntu 24.04 amd64. Other distributions are not certified.

The installed RC20 package also allows a session-only command mode without a model or API key. Open Astra OS from the applications menu. Choose the local model download (Qwen3 1.7B Q8, about 1.83 GB), select an existing compatible GGUF model, or explicitly select an optional API provider. Local inference needs no cloud key. Internet access is needed for downloads, websites and cloud services. Vosk is default; optional GigaAM v3 int8 (260,582,083 bytes) requires explicit download consent; the test was synthetic, not a physical microphone. The package is unsigned; SHA-256 verifies integrity, not publisher signature. Actual APT update/rollback on a user PC is not verified.

## Windows x64

[Windows 1.1.1 RC7](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc7) is the latest **experimental**, unsigned noncommercial preview, not a stable release. Publisher-reported GigaAM v3 int8: 16/20 exact synthetic noisy Russian phrases, WER 6/67 (~8.96%), median 1.222 s, warmup 5.847 s; after tuning, 20/20 expected routes on the same transcripts (not independent STT accuracy). Synthetic microphone device 39/39; research 70/70 (60 local + 10 network/clarification), links checked separately from model conclusions. Real WebView2 and Chrome headless on local pages each 29/29 expected outcomes: 27 verified actions, one clarification, one expected missing-element failure. The actual Opera window was NOT TESTED in RC7, only routing. Synthetic local manual login/handoff 19/19, not remote cloud browsing or actual account. Qwen3 1.7B Q8_0 CPU two correct answers to one question about Prague: startup 36.002 s, first 28.874 s, repeat 2.359 s (53/54 input tokens cached), working set 1756/1761 MiB. GPT-OSS 120B through Groq one correct answer 0.784 s HTTP 200. No Qwen3 8B test, no general 100-case result. Chess controller 22/22 offline, no live moves; DOCX/TXT 9+5 checks, XML-only large text, not opened in Word. EXE `--verify` 110.04 s/code 0 isolated extraction; 4732 core + 588 chess SHA/CRC/manifest checks. Not a clean install or full profile upgrade. Physical microphone, ordinary Opera/browser sessions, real accounts, remote session, clean other PC, full RC6→RC7 user profile, Word, Linux and general dialogue remain NOT TESTED. Independently verified all 14 published files (13 checksum entries plus checksum list), both ZIP CRCs, 276 source Git blobs + NOTICE and unsigned PE32+; EXE not executed on Linux. Silero TTS remains noncommercial (bundled CC BY-NC 4.0, historical upstream BY-NC-SA wording needs review). [Publisher test report](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/TESTS.md) · [Evidence](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/AstraOS-1.1.1-rc7-Windows-Evidence.zip).

RC7 installer: `AstraOS-1.1.1-rc7-Windows-x64.exe`, 368,832,694 bytes, SHA-256 `850c0d038cfa7ed985f26164909d97ed962682d3792437748694c9807dc1b6e0`. Back up your profile before attempting an update. Voice-mode button enables conversation; input microphone is dictation. Wake waiting requires separate opt-in. New GigaAM setup needs Internet; no real user-profile upgrade is certified. RC6 and RC5 remain available for experimental rollback.

[Windows 1.1.1 RC6](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc6) remains an earlier **experimental**, unsigned noncommercial rollback, not a stable release. Publisher-reported Windows 11 / 8 GB checks: 22/22 synthetic Russian GigaAM scenarios (four noise signals suppressed), Vosk 45/45, pace/level/pause 37/37; actual listener fed synthetic PCM instead of WinMM. Local pages: 18/18 expected outcomes each for WebView2 159, Chrome 159 headless, Opera 142 in a separate dedicated window (14 verified actions, three clarifications, one unsupported). Opera measured 528 ms for a new tab and 11 ms for select-by-name, excluding speech and external page load. Public research 25/25 scoped fixture/rule/request checks including real Open-Meteo and ECB. Installer `--verify` 96.35 s, code 0, isolated extraction (4727 core + 588 chess files): not clean installation or a real upgrade. One earlier high-load run produced an overly dark 3D avatar (FAIL); subsequent clean/restart captures were normal, cause unresolved. Earlier WebView2 and Opera cleanup timeouts observed; final fixtures completed. Physical microphone, ordinary browser sessions, arbitrary sites, real accounts, clean machine, full RC5→RC6 user-profile upgrade, OS DPI, cloud, general 100-case Qwen dialogue and Linux are not certified. Independently verified all 14 published files (13 checksum entries plus checksum list), both ZIP CRCs and unsigned PE; EXE not executed on Linux. Silero voice remains noncommercial, see bundled CC BY-NC 4.0 notice and historical upstream BY-NC-SA licensing discrepancy; review required. [Publisher test report](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc6/TESTS.md) · [Evidence](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc6/AstraOS-1.1.1-rc6-Windows-Evidence.zip).

RC6 installer: `AstraOS-1.1.1-rc6-Windows-x64.exe`, 368,793,679 bytes, SHA-256 `eb2f2727a03dd26076071552dac940a97df3f21db216d7da315559442df31bc6`. GigaAM v3 int8 Russian pack (about 246 MB) is offered by default during setup/update; opt out or preserve an existing engine choice. The actual component test downloaded the network package into an isolated folder and separately started the real installer child from verified cache, reusing 0 network bytes on repeat. This does not certify full upgrade. Verify whichever installer you choose.

[Windows 1.1.1 RC5](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc5) remains an earlier **experimental**, unsigned noncommercial rollback (Silero CC BY-NC 4.0 in the bundled notice; upstream historical BY-NC-SA wording requires licensing review). All 14 listed asset checksums and both ZIPs were independently verified; the EXE was not executed in Linux. Publisher-reported RC5 checks: Vosk synthetic WAV 45/45, pace/noise fixtures 37/37, GigaAM exact recognition 7/8 (one miss), median 798 ms with first 8556 ms; live listener accepted synthetic PCM instead of WinMM. The RC5 `--verify` run checked installer streams (77.09 s, exit 0), not clean installation. Physical microphone, ordinary browser control in RC5, actual clean Windows installation, OS DPI, cloud and long-session stability remain unverified. Earlier [RC2](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc2) and [RC1](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc1) remain available for experimental rollback/archive. RC4 was withdrawn; it is not a public offering.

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

The public Linux RC20 source archive (82,414,657 bytes) and exact Debian package (65,325,036 bytes) are in the release assets; the checksums correspond to the accepted build and official mirror. Source SHA-256: `ac7a08a9f4faf274fc993e180f139065215ae7d82650a4e810b21744c2863e7c`. Keep [RC19](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc19) and [RC18](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc18) available for rollback. Keep this exact archive, package and their sidecars for a reproducibility check. The prior [RC4 release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc4) included a source archive from which a prior package rebuild matched the published RC4 package hash exactly; that fact is not itself proof of RC20 reproducibility.

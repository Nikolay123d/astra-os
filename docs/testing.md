# Release evidence and known limitations

| Version | Status | Evidence |
| --- | --- | --- |
| Linux 1.1.0 RC19 Aurora | Current experimental release candidate | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc19), [native acceptance CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52560284047), [acceptance report](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc19/AURORA-RC19-QA-RU.md) |
| Linux 1.1.0 RC18 | Historical experimental release candidate | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc18), [native acceptance CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52541298108) |
| Linux 1.1.0 RC14 | Historical experimental release candidate | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc14), [native acceptance CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52529035967) |
| Linux 1.1.0 RC13 | Historical experimental release candidate | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc13), [native acceptance CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52515021173) |
| Linux 1.1.0 RC8 | Experimental release candidate | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc8), [native acceptance CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52504713266) |
| Linux 1.1.0 RC6 | Experimental release candidate | [GitHub assets and test report](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc6), [native acceptance CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52436342304) |
| Linux 1.1.0 RC5 | Experimental release candidate | [GitHub assets and test report](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc5) |
| Linux 1.1.0 RC4 | Experimental release candidate | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc4), [CI log](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52426641089), [report](https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/qa-rc4.json) |
| Windows x64 1.1.1 RC7 | Latest unsigned experimental noncommercial preview, stable HOLD | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc7) — publisher-reported checks; independently verified bytes, not Dot Windows runtime |
| Windows x64 1.1.1 RC6 | Earlier unsigned experimental rollback, stable HOLD | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc6) — publisher-reported native checks; asset hashes independently verified, not Dot Windows certification |
| Windows x64 1.1.1 RC5 | Earlier unsigned experimental rollback, stable HOLD | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc5) — publisher-reported native checks; asset hashes independently verified, not Dot Windows certification |
| Windows x64 1.1.1 RC2 | Separate unsigned noncommercial test build, stable HOLD | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc2) — publisher-reported native Windows evidence, independently verified asset hashes, not Dot Windows certification |
| Windows x64 1.1.1 RC1 | Archived unsigned noncommercial test build | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc1) — publisher-reported native evidence, not independent Dot Windows certification |
| Windows x64 1.1.0 beta | Experimental release | [GitHub assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-windows-beta) |

The earlier prereleases were mirrored into this standalone repository with the original payload hashes and exact binary content. [Initial verified import](https://github.com/Nikolay123d/astra-os/actions/runs/52436235269) · [RC6 verified import](https://github.com/Nikolay123d/astra-os/actions/runs/52437233503). [RC8 verified import](https://github.com/Nikolay123d/astra-os/actions/runs/52507641183). The historical [source publication](https://github.com/Nikolay123d/nikolaj-dev-landing/releases) remains unchanged.

## RC19 Aurora native acceptance

**RC19 Aurora (current experimental Linux prerelease):** exact installed Ubuntu 24.04 GTK/WebKit, Aurora UI 20/20, core/global command and independent overlay 16/16, browser 22/22, updater preparation 8/8, interactive tour 44/44 and restart 4/4. Repeated startup 5/5, planner 11/11, old UI 12/12 and browser start 15/15. Browser outcomes 48/48 expected (42 actions, six safe refusals), median core 5 ms/complete 84 ms, zero LLM calls; handoff 31/31; synthetic Vosk voice 42/42 (3/3 wakes, median 3793 ms), final synthetic STOP 15/15. Both pinned local Qwen models passed 7/7 narrow objective and 7/7 global overlay/panel cases; three manual-review rows per model remain, and 1.7B called itself AI then human in the same response, whereas 8B explicitly said it was not human. Not general dialogue accuracy. The separate focused STOP diagnostic was 153/153 raw and 153/153 actual virtual microphone inputs, not physical hardware; earlier distinct builds missed two of 60 stop cases. Official Python, ECB, NASA and limited Wikipedia results independently matched; NASA confirmed both Voyager dates, Wikipedia corroborated only Voyager 1. The native browser is local WebKit, not a cloud service. The isolated Chromium adapter fixture passed 18 expected outcomes, but ordinary Chrome/Opera, physical toolbar grant, real accounts, physical microphone, DRM, Wayland, actual APT upgrade and OS-level fractional DPI remain unverified. Planner reminders while app runs, overdue on reopen. [Release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc19) · [Native CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52560284047) · [Full acceptance report](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc19/AURORA-RC19-QA-RU.md) · [Scope and limitations](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc19/RELEASE-SCOPE.md).

## RC18 native acceptance

**RC18 (historical experimental Linux prerelease):** actual installed GTK/WebKit on Ubuntu 24.04: dark 3D startup 5/5, optional tutorial 32/32 plus 3/3 after restart, local encrypted planner 11/11, UI 12/12, native local browser start 15/15. Confirmed cancellation of delayed microphone opt-in on close and termination of actual eSpeak playback to a virtual sink when a recognized stop was injected; no physical microphone. Retested command mode 14/14, browser 48/48 expected (42 actions, six safe refusals), handoff 31/31, Vosk 42/42 synthetic prompts (3/3 wakes, median 3806 ms), catalogue 5/5 without launching apps and research 12/12 fixture checks plus independently matched Python.org, ECB and MediaWiki/NASA live checks; live weather passed. Both actual local Qwen models passed 7/7 narrow objective checks, but 1.7B again claimed to be both AI and human; 8B clearly stated non-human AI. This is not a general model-quality score. The browser is a separate **local** WebKit window, not a remote cloud browser. External Chrome/Opera, private accounts, DRM, Wayland and physical microphones are not certified. Planner notifications operate while Astra runs; overdue items are handled when reopened. [Release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc18) · [Native CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52541298108) · [Exact evidence](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc18/AstraOS-RC18-Native-Evidence.zip).

## Windows RC7 scope

[Windows 1.1.1 RC7](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc7) is the latest **experimental**, unsigned noncommercial preview, not a stable release. Publisher-reported GigaAM v3 int8: 16/20 exact synthetic noisy Russian phrases, WER 6/67 (~8.96%), median 1.222 s, warmup 5.847 s; after tuning, 20/20 expected routes on the same transcripts (not independent STT accuracy). Synthetic microphone device 39/39; research 70/70 (60 local + 10 network/clarification), links checked separately from model conclusions. Real WebView2 and Chrome headless on local pages each 29/29 expected outcomes: 27 verified actions, one clarification, one expected missing-element failure. The actual Opera window was NOT TESTED in RC7, only routing. Synthetic local manual login/handoff 19/19, not remote cloud browsing or actual account. Qwen3 1.7B Q8_0 CPU two correct answers to one question about Prague: startup 36.002 s, first 28.874 s, repeat 2.359 s (53/54 input tokens cached), working set 1756/1761 MiB. GPT-OSS 120B through Groq one correct answer 0.784 s HTTP 200. No Qwen3 8B test, no general 100-case result. Chess controller 22/22 offline, no live moves; DOCX/TXT 9+5 checks, XML-only large text, not opened in Word. EXE `--verify` 110.04 s/code 0 isolated extraction; 4732 core + 588 chess SHA/CRC/manifest checks. Not a clean install or full profile upgrade. Physical microphone, ordinary Opera/browser sessions, real accounts, remote session, clean other PC, full RC6→RC7 user profile, Word, Linux and general dialogue remain NOT TESTED. Independently verified all 14 published files (13 checksum entries plus checksum list), both ZIP CRCs, 276 source Git blobs + NOTICE and unsigned PE32+; EXE not executed on Linux. Silero TTS remains noncommercial (bundled CC BY-NC 4.0, historical upstream BY-NC-SA wording needs review). [Publisher test report](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/TESTS.md) · [Evidence](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc7/AstraOS-1.1.1-rc7-Windows-Evidence.zip).

## Windows RC6 scope

[Windows 1.1.1 RC6](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc6) remains an earlier **experimental**, unsigned noncommercial rollback, not a stable release. Publisher-reported Windows 11 / 8 GB checks: 22/22 synthetic Russian GigaAM scenarios (four noise signals suppressed), Vosk 45/45, pace/level/pause 37/37; actual listener fed synthetic PCM instead of WinMM. Local pages: 18/18 expected outcomes each for WebView2 159, Chrome 159 headless, Opera 142 in a separate dedicated window (14 verified actions, three clarifications, one unsupported). Opera measured 528 ms for a new tab and 11 ms for select-by-name, excluding speech and external page load. Public research 25/25 scoped fixture/rule/request checks including real Open-Meteo and ECB. Installer `--verify` 96.35 s, code 0, isolated extraction (4727 core + 588 chess files): not clean installation or a real upgrade. One earlier high-load run produced an overly dark 3D avatar (FAIL); subsequent clean/restart captures were normal, cause unresolved. Earlier WebView2 and Opera cleanup timeouts observed; final fixtures completed. Physical microphone, ordinary browser sessions, arbitrary sites, real accounts, clean machine, full RC5→RC6 user-profile upgrade, OS DPI, cloud, general 100-case Qwen dialogue and Linux are not certified. Independently verified all 14 published files (13 checksum entries plus checksum list), both ZIP CRCs and unsigned PE; EXE not executed on Linux. Silero voice remains noncommercial, see bundled CC BY-NC 4.0 notice and historical upstream BY-NC-SA licensing discrepancy; review required. [Publisher test report](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc6/TESTS.md) · [Evidence](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc6/AstraOS-1.1.1-rc6-Windows-Evidence.zip).

## Windows RC5 scope

[Windows 1.1.1 RC5](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc5) remains an earlier **experimental**, unsigned noncommercial rollback (Silero CC BY-NC 4.0 in the bundled notice; upstream historical BY-NC-SA wording requires licensing review). All 14 listed asset checksums and both ZIPs were independently verified; the EXE was not executed in Linux. Publisher-reported RC5 checks: Vosk synthetic WAV 45/45, pace/noise fixtures 37/37, GigaAM exact recognition 7/8 (one miss), median 798 ms with first 8556 ms; live listener accepted synthetic PCM instead of WinMM. The RC5 `--verify` run checked installer streams (77.09 s, exit 0), not clean installation. Physical microphone, ordinary browser control in RC5, actual clean Windows installation, OS DPI, cloud and long-session stability remain unverified. Earlier [RC2](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc2) and [RC1](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc1) remain available for experimental rollback/archive. RC4 was withdrawn; it is not a public offering.

## Windows RC2 scope

Publisher-reported Windows tests: 45/45 synthetic voice records, 42/42 local Chrome and Opera scenarios each, 25/25 WebView2/application-control fixture tests. Two disposable profiles; local persistence and audio events checked with muted output. One load test hung and another did not reach controller within 50 s; last two WebView2 starts 2.61 and 61.56 s. Physical microphone, quiet/long sessions, real installed games, clean Windows on another computer and cross-monitor DPI not verified. All 11 published payload checksums and two ZIP archives independently checked, unsigned EXE not executed on Linux. Silero CC BY-NC 4.0. [Release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.1-windows-rc2) · [Changelog](https://github.com/Nikolay123d/astra-os/releases/download/v1.1.1-windows-rc2/CHANGELOG.md). This is not Linux proof.

## RC14 native acceptance

**RC14 (historical Linux prerelease):** 14/14 installed native command-mode checks and 7/7 unit tests, including no-model commands, microphone permission/revocation, explicitly confirmed built-in WebKit opening/search, and actual local eSpeak WAV speed/pitch tests. Retested 48/48 expected WebKit outcomes (42 actions, six safe refusals), 42/42 synthetic voice cases, 31 handoff checks, and 5/5 display-only catalogue checks. Two actual local targeted dialogue/memory retests 7/7 each; 1.7B still produced contradictory self-identification, so general quality is not certified. Physical microphones, third-party accounts, ordinary Chrome/Opera, desktop automation, Wayland and Windows are not certified by RC14. [Release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc14) · [Native CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52529035967).

## RC13 native acceptance

**RC13 (historical Linux prerelease):** 48/48 expected native WebKit outcomes (42 actions, six safe refusals), 42/42 synthetic voice cases (median 3799 ms), 31 local manual-handoff checks. Verified public Python, ECB and NASA/MediaWiki source paths; five opt-in display-only catalog checks. Separate narrow dialogue/memory retest 7/7 per model. The wider dialogue suite was 16/17 objective passes for 1.7B; the 8B run ended after 7/17 cases (4 passes, 3 fails, 10 untested). Subjective persona quality remains limited; physical microphones, ordinary Chrome/Opera, desktop window automation, and Windows are not certified by RC13. [Release](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc13) · [Native CI](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52515021173) · [Targeted test](https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52519448340) · [Verified mirror](https://github.com/Nikolay123d/astra-os/actions/runs/52521103071).

## RC8 native acceptance

48/48 WebKit outcomes (42 actions, 6 refusals), 31 safe manual-handoff checks on a synthetic account, both local models, direct official Python index read independently matched and a live Open-Meteo forecast succeeded. Five actual UI routes and five viewport sizes, 42/42 synthetic voice cases, native espeak WAV, opt-in X11 movement and pause under busy/manual states. Actual measured RSS 2273.7 / 8619.9 MiB and isolated ordinary probes 1559 / 3531 ms. Not a general accuracy claim. No physical microphone, external browser or arbitrary-site certification. [Exact RC8 evidence](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc8).

## RC6 native browser and voice acceptance

- Browser: **46/46 expected results**, 42 successful actions and four safe refusals; Qwen3 1.7B / 8B native configurations.
- Browser actions required **zero LLM calls**; median core 5 ms, median end-to-end command 82 ms.
- RC6 measured RSS 4209.9 / 9477.0 MiB for Qwen3 1.7B / 8B configurations; individual ordinary LLM probe 865 / 3270 ms. These are isolated probes, not a general accuracy or performance claim.
- Voice A/B on identical synthetic virtual-microphone prompts: **42/42 RC6 versus 36/42 RC5**.
- 33/33 positive commands and 9/9 negative cases; wake recognition 3/3 versus 1/3. Median voice path 3790 ms versus 3879 ms.
- These results are controlled-fixture evidence, not proof for real sites or physical microphone use. The Groq API was not tested.

[Release evidence](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc6) includes browser and parser reports, voice RC6/A-B reports and actual screenshots. Historical RC5 measurements below were separate from the RC6 measurements above.

## RC5 browser command verification

Real Qwen3 1.7B Q8 and 8B Q4_K_M model configurations, native WebKit browser fixture:

- **46/46 expected outcomes**, 23 per configuration.
- 42 successful actions, four safe refusals; these are capability-and-safety tests, not language-model accuracy tests.
- Browser actions made zero language-model calls.
- Median deterministic core command time: **5 ms**. Median end-to-end command time: **81.5 ms**.
- Measured RSS: **4209.7 MiB** and **9477.0 MiB**, respectively.
- One ordinary model-response probe per configuration: 875 ms / 3118 ms. Do not extrapolate this to all requests.
- Verify the observed page state; safe refusal is a successful test outcome when the expected behavior is refusal.

See `browser-qa.json`, `parser.json` and the real browser/fullscreen screenshots in the [RC5 release assets](https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc5). Results concern the controlled fixture; actual websites may use other DOMs, access controls, or players. Physical audio hardware and real Groq calls are not covered by this suite.

## RC4 historical local benchmark

Qwen3 1.7B Q8, real 100-request test, no cloud or API key:
- 88/100 strictly accepted; 12 incorrect.
- Previous comparable RC2 score: 52/100.
- Median total response: 424.5 ms; median first token: 307 ms; p95 response: 789 ms.
- Median process RSS: 2278 MiB; peak RSS: 2309 MiB. This is inference process memory, not total system requirement.
- Actual installed GTK/X11 test, browser opening, independent desktop avatar, memory, deterministic calculations, synthetic voice test.

Qwen3 8B Q4_K_M was separately smoke-tested in a model-switch sequence. On the available CPU, this manager test observed approximately 7.57 GB process RSS and short responses of 3.405–8.098 seconds. It was **not** the same 100-request benchmark. No accuracy percentage is asserted for 8B.

## Not verified by this report

Physical microphone, Wayland, a real GPU, external Linux chessboard integration, GPT-OSS 120B/Groq API calls, server-side unique-IP counts, arbitrary real websites, and Windows installation on the current Linux test machine are not verified. Some synthetic voices also fail recognition. Browser and voice interactions vary by site, hardware and permissions. Do not advertise complete support based only on screenshots.

## Release gate

- Preserve original binaries and source archive and attach SHA-256.
- Separate a release candidate from a stable release.
- Check installation from the actual package, model/runtime startup, app entry point, action results and negative/security cases.
- Publish exact tests, hardware, sample size and limitations. Model scores are not interchangeable with deterministic skill tests.
- Never overwrite a historical release silently; create a new tag when changing a package.

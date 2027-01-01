# Install or update

Ask the user before you install or update anything. These lines are pinned to one release, so everybody gets the same bytes.

## What it needs

- **x86-64 with AVX2**, or Arm64 with the dot product instructions (Graviton 2 or newer, not a Raspberry Pi 4): `grep -qwE 'avx2|asimddp' /proc/cpuinfo && echo fine`. In a virtual machine without it, the CPU type has to be changed to `host`.
- glibc 2.28 or newer: Debian 10, Ubuntu 20.04, RHEL 8. Not Alpine; use Docker there. On a Mac: macOS 15 and Apple silicon.
- `curl`, `ca-certificates` and at least one font package.

## Debian, Ubuntu, WSL

```bash
sudo apt-get update
sudo apt-get install -y curl ca-certificates fonts-liberation fonts-noto-color-emoji

curl -fsSLo /tmp/bb-install.sh https://raw.githubusercontent.com/context-dot-dev/blood-browser/f0302b6f00984a7d9acc06bffe0abf56ca9d5ffa/install.sh
echo '6e16b5fab3eb124825a8696c750970265adc139b6063a03d5c18a47519dfd2ac  /tmp/bb-install.sh' | sha256sum -c - &&
  sh /tmp/bb-install.sh --version v0.1.13
```

The first hash checks the installer, and the installer checks the program against the checksums of the release. `--version` pins it. Open a new terminal, or run the `export PATH` line that the installer prints. With `sudo`, it goes to `/usr/local/bin` for everybody.

## Without installing

```bash
npx -y @context-dot-dev/blood-browser@0.1.13 markdown https://example.com        # Node 20 or newer
docker run --rm ghcr.io/context-dot-dev/blood-browser:0.1.13 markdown https://example.com
```

## Native Windows, page commands only

```powershell
$ProgressPreference = 'SilentlyContinue'
Invoke-WebRequest -UseBasicParsing -OutFile install.ps1 https://github.com/context-dot-dev/blood-browser/releases/download/v0.1.13/install.ps1
if ((Get-FileHash .\install.ps1).Hash -ne 'dc010b2a61acd28f84e92c9203632461714c797ca7c79d29591d41f326c9faff') { throw 'unexpected installer' }
Unblock-File .\install.ps1
Set-ExecutionPolicy -Scope Process RemoteSigned -Force      # this window only
.\install.ps1 -Version v0.1.13 -AddToPath
```

`serve`, `mcp`, `run` and `agent` need WSL. In Windows PowerShell 5.1 pass JSON through a file (`--spec '@spec.json'`), because it strips the quotes from arguments.

## Check

```bash
blood-browser version && blood-browser doctor
python3 scripts/bb_selftest.py
```

## Update

The project releases often, at times several versions a day, and some change behaviour. Read the changes, install the new version the same way, then run the self-test. If it reports `CHANGED`, tell the user which statements of this skill need a correction.

In an interactive terminal, 0.1.13 looks for a newer release once a day. After a pinned install it only mentions it. After the installer that ships with 0.1.13 it asks `Update now? [Y/n]`, and Enter means yes. `BLOOD_BROWSER_NO_UPDATE_NOTIFIER=1` turns both off.

## Remove

`sh /tmp/bb-install.sh uninstall`, with `sudo` if you installed it that way. The font index in `~/.cache/blood-browser` and the settings in `~/.blood-browser-agent` stay behind; delete them if you like.

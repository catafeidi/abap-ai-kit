<#
.SYNOPSIS
  Sets up this Windows machine to run Claude Code and the kit in a dev container. Safe to run again.

.DESCRIPTION
  Asks how the containers should run, then does the work for that choice:

  wsl      Docker Engine inside WSL2 (recommended). Open source and free for everyone, also for
           companies. Installs WSL2 and Ubuntu if missing (admin prompt, Windows may ask to
           restart), Docker Engine in Ubuntu (scripts/devcontainer/wsl-docker.sh), clones the kit
           into the Ubuntu home, installs the VS Code extensions WSL and Dev Containers and opens
           the kit in VS Code through WSL.
  existing Docker Desktop, Podman Desktop or Rancher Desktop that is already installed, for example
           with your company's licence. Checks that it answers, installs the Dev Containers
           extension and opens the kit in VS Code. Docker Desktop is free only for personal use,
           education, non-commercial open source and companies with fewer than 250 employees and
           less than USD 10 million annual revenue.
  none     No container: runs install.ps1 on Windows. Claude Code then runs with the rights of your
           Windows user, on all your drives.

  Administrator rights: start the script as your normal user. Only the WSL2 / Ubuntu install needs
  them; the script asks for them itself (an administrator prompt, UAC) for that step. Do not run
  the whole script as administrator: the VS Code extensions and the WSL setup would then be made
  for the administrator account, not for you.

  Run it in your own PowerShell window. The WSL step opens windows that only you can answer (the
  administrator prompt, the Ubuntu user name and password) and waits for them; started from an AI
  assistant's shell it waits there without showing anything.

  Why a container: guidelines/devcontainer.md. Assistants that run this script for a person must
  ask that person the question first and pass the answer as -Runtime.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\setup-container.ps1
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\setup-container.ps1 -Runtime wsl -DryRun
#>
param(
    [ValidateSet('ask', 'wsl', 'existing', 'none')][string]$Runtime = 'ask',
    [string]$Distro = 'Ubuntu',
    [string]$KitDir = 'ai-kit',
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$Kit = Split-Path -Parent $PSScriptRoot
$env:WSL_UTF8 = '1'   # wsl.exe writes UTF-16 otherwise

function Say($text) { if ($DryRun) { Write-Output "[dry] $text" } else { Write-Output $text } }
function Stop-Setup($text) { Write-Output ''; Write-Output $text; exit 1 }

# Native command, output captured; stderr must not turn into a PowerShell error.
function Invoke-Native([string]$exe, [string[]]$arguments) {
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    try { $out = & $exe @arguments 2>&1 | ForEach-Object { "$_" -replace "`0", '' } }
    finally { $ErrorActionPreference = $old }
    [pscustomobject]@{ Code = $LASTEXITCODE; Out = (($out | Where-Object { $_ -ne '' }) -join "`n").Trim() }
}

function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    (New-Object Security.Principal.WindowsPrincipal($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-Distros {
    if (-not (Get-Command wsl.exe -ErrorAction SilentlyContinue)) { return @() }
    $r = Invoke-Native 'wsl.exe' @('--list', '--quiet')
    if ($r.Code -ne 0) { return @() }
    @($r.Out -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ })
}

function Install-VSCodeExtensions([string[]]$ids) {
    if (-not (Get-Command code -ErrorAction SilentlyContinue)) {
        Stop-Setup "VS Code is missing (or 'code' is not on PATH). Install it from https://code.visualstudio.com (or: winget install -e --id Microsoft.VisualStudioCode), open a new terminal and run this script again."
    }
    $have = (Invoke-Native 'code' @('--list-extensions')).Out -split "`n"
    foreach ($id in $ids) {
        if ($have -contains $id) { continue }
        Say "install VS Code extension $id"
        if (-not $DryRun) { $null = Invoke-Native 'code' @('--install-extension', $id) }
    }
}

# --- company proxy that inspects TLS (Zscaler, Netskope, ...) ----------------------------------
# Windows builds the chain of a few hosts the container needs. A root that is not in Microsoft's
# public root list (Cert:\LocalMachine\AuthRoot) was added by the company: a proxy re-signs that
# traffic, and Linux, Docker Engine and the container do not trust it until it is installed there.
# A public root that is missing from AuthRoot only adds a harmless extra certificate.
function Get-CompanyRootCertificates {
    $roots = @{}
    foreach ($h in 'mcr.microsoft.com', 'ghcr.io', 'www.python.org', 'registry.npmjs.org') {
        $tcp = $null; $ssl = $null; $seen = @{}
        try {
            $tcp = New-Object Net.Sockets.TcpClient($h, 443)
            # The chain built during the handshake includes the intermediates the server (proxy) sends;
            # a chain built later from the server certificate alone stops short of the root.
            $check = {
                param($sender, $cert, $chain, $errors)
                $top = $chain.ChainElements[$chain.ChainElements.Count - 1].Certificate
                $seen.root = New-Object Security.Cryptography.X509Certificates.X509Certificate2 (, $top.RawData)
                $seen.complete = ($top.Subject -eq $top.Issuer)
                $true
            }
            $ssl = New-Object Net.Security.SslStream($tcp.GetStream(), $false, $check)
            $ssl.AuthenticateAsClient($h)
            $root = $seen.root
            if ($root -and $seen.complete -and -not (Test-Path "Cert:\LocalMachine\AuthRoot\$($root.Thumbprint)")) {
                $roots[$root.Thumbprint] = $root
            }
        } catch {
            # no connection to this host: nothing to learn from it
        } finally {
            if ($ssl) { $ssl.Dispose() }; if ($tcp) { $tcp.Dispose() }
        }
    }
    @($roots.Values)
}

# Writes the certificates as PEM (*.crt) into $dir and returns the file paths.
function Save-Certificates($certs, [string]$dir) {
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    foreach ($c in $certs) {
        $name = ($c.GetNameInfo('SimpleName', $false) -replace '[^A-Za-z0-9]+', '-').Trim('-').ToLower()
        $file = Join-Path $dir "$name.crt"
        $pem = "-----BEGIN CERTIFICATE-----`n" + [Convert]::ToBase64String($c.RawData, 'InsertLineBreaks') + "`n-----END CERTIFICATE-----`n"
        [IO.File]::WriteAllText($file, ($pem -replace "`r", ''))
        $file
    }
}

# --- the question ------------------------------------------------------------------------------
if ($Runtime -eq 'ask') {
    Write-Output @'
How do you want to run Claude Code and the kit?

  1  Docker Engine in WSL2 (recommended)
     Free for everyone, also for companies. Installs WSL2, Ubuntu and Docker Engine if missing.
  2  A container tool you already have: Docker Desktop, Podman Desktop or Rancher Desktop
     For example with your company's licence. Docker Desktop is free only for personal use,
     education, non-commercial open source and companies with fewer than 250 employees and
     less than USD 10 million annual revenue.
  3  No container: install directly on Windows
     Claude Code then works with the rights of your Windows user, on all your drives.

'@
    switch (Read-Host 'Your choice [1]') {
        { $_ -in '', '1' } { $Runtime = 'wsl' }
        '2' { $Runtime = 'existing' }
        '3' { $Runtime = 'none' }
        default { Stop-Setup 'Unknown choice. Run the script again and answer 1, 2 or 3.' }
    }
}

$companyRoots = @()
if ($Runtime -ne 'none') {
    $companyRoots = @(Get-CompanyRootCertificates)
    foreach ($c in $companyRoots) {
        Say "company root certificate found (a proxy inspects TLS): $($c.GetNameInfo('SimpleName', $false)), valid until $($c.NotAfter.ToString('yyyy-MM-dd'))"
    }
}

# --- 3: no container ---------------------------------------------------------------------------
if ($Runtime -eq 'none') {
    Write-Output 'Without a container, a command you approve once can reach everything your Windows user can.'
    Write-Output 'You can switch later: run this script again and choose 1 or 2.'
    & "$PSScriptRoot\install.ps1" -DryRun:$DryRun
    exit $LASTEXITCODE
}

# --- 2: container tool already installed -------------------------------------------------------
if ($Runtime -eq 'existing') {
    $engine = $null
    foreach ($exe in 'docker', 'podman') {
        if ((Get-Command $exe -ErrorAction SilentlyContinue) -and (Invoke-Native $exe @('info')).Code -eq 0) { $engine = $exe; break }
    }
    if (-not $engine) {
        Stop-Setup 'Neither docker nor podman answers. Start Docker Desktop, Podman Desktop or Rancher Desktop, wait until it is running, then run this script again.'
    }
    Say "container engine: $engine"
    if ($companyRoots.Count -gt 0) {
        # Docker Desktop pulls with the Windows certificate store; the image needs them in local\certs
        Say "save the company root certificates to $Kit\local\certs (built into the dev container image)"
        if (-not $DryRun) { $null = Save-Certificates $companyRoots "$Kit\local\certs" }
    }
    Install-VSCodeExtensions @('ms-vscode-remote.remote-containers')
    if ($engine -eq 'podman') {
        Write-Output 'Podman: set "dev.containers.dockerPath": "podman" in your VS Code user settings once.'
    }
    Say "open $Kit in VS Code"
    if (-not $DryRun) { $null = Invoke-Native 'code' @($Kit) }
    Write-Output ''
    Write-Output 'Next, in VS Code: click "Reopen in Container" (or F1 > Dev Containers: Reopen in Container).'
    Write-Output 'The first build takes a few minutes. Then run "claude" in the VS Code terminal.'
    exit 0
}

# --- 1: Docker Engine in WSL2 ------------------------------------------------------------------
if (-not ((Get-Distros) -contains $Distro)) {
    Say "install WSL2 and $Distro (needs administrator rights; Windows may ask to restart)"
    if ($DryRun) { Say "stop here: the next steps need $Distro"; exit 0 }
    if (-not (Test-Admin)) {
        Write-Output 'Windows now asks for administrator rights (UAC): approve it. Only this step needs them.'
    }
    Write-Output "A window opens and downloads $Distro. Then choose a user name and a password for Linux (they"
    Write-Output 'are not your Windows login) and type "exit" in that window. If Windows asks to restart, restart'
    Write-Output 'and run this script again.'
    # --web-download: straight from the internet. The default goes through the Microsoft Store,
    # which company policies, proxies or a VPN often block: it then stays at 0% for good.
    $wslArgs = @('--install', '-d', $Distro, '--web-download')
    if (Test-Admin) { & wsl.exe @wslArgs }
    else { Start-Process -FilePath 'wsl.exe' -ArgumentList $wslArgs -Verb RunAs -Wait }
    if (-not ((Get-Distros) -contains $Distro)) {
        Stop-Setup "$Distro is not ready yet. Restart Windows if it asked for it, finish the $Distro setup (user name and password), then run this script again."
    }
}

$versions = (Invoke-Native 'wsl.exe' @('--list', '--verbose')).Out -split "`n"
$line = $versions | Where-Object { $_ -match "^\*?\s*$([regex]::Escape($Distro))\s" } | Select-Object -First 1
if ($line -and $line.Trim() -match '\s1$') {
    Say "convert $Distro to WSL 2"
    if (-not $DryRun) { & wsl.exe --set-version $Distro 2 }
}

$wslUser = (Invoke-Native 'wsl.exe' @('-d', $Distro, '--', 'whoami')).Out
if (-not $wslUser -or $wslUser -eq 'root') {
    Stop-Setup "$Distro has no Linux user yet. Open $Distro from the Start menu, choose a user name and password, type exit, then run this script again."
}
Say "WSL distribution $Distro, user $wslUser"

if (Test-Path "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe") {
    Write-Output "Note: Docker Desktop is installed. Turn off its WSL integration for $Distro (Settings > Resources >"
    Write-Output "WSL integration), otherwise its docker command is used in $Distro instead of Docker Engine."
}

$certDirWsl = $null
if ($companyRoots.Count -gt 0) {
    # Ubuntu (apt, git, Docker Engine pulls) trusts them before Docker is installed
    Say "install the company root certificates in $Distro (/usr/local/share/ca-certificates)"
    if (-not $DryRun) {
        $certDir = "$Kit\local\certs"   # local\ is never committed
        $null = Save-Certificates $companyRoots $certDir
        $certDirWsl = (Invoke-Native 'wsl.exe' @('-d', $Distro, '--', 'wslpath', '-a', ($certDir -replace '\\', '/'))).Out
        $r = Invoke-Native 'wsl.exe' @('-d', $Distro, '-u', 'root', '--', 'sh', '-c',
            "cp '$certDirWsl'/*.crt /usr/local/share/ca-certificates/ && update-ca-certificates >/dev/null && (systemctl is-active -q docker && systemctl restart docker || true)")
        if ($r.Code -ne 0) { Stop-Setup "Installing the company root certificates in $Distro failed:`n$($r.Out)" }
    }
}

$script = (Invoke-Native 'wsl.exe' @('-d', $Distro, '--', 'wslpath', '-a', ("$PSScriptRoot\devcontainer\wsl-docker.sh" -replace '\\', '/'))).Out
$shArgs = @('-d', $Distro, '-u', 'root', '--', 'bash', $script, '--user', $wslUser, '--kit-dir', $KitDir)
if ($DryRun) { $shArgs += '--dry-run' }
& wsl.exe @shArgs
if ($LASTEXITCODE -eq 10) {
    Say "restart $Distro (systemd)"
    & wsl.exe --terminate $Distro | Out-Null
    & wsl.exe @shArgs
}
if ($LASTEXITCODE -ne 0) { Stop-Setup "The setup inside $Distro stopped (exit code $LASTEXITCODE). The lines above say why; fix it and run this script again." }

if (-not $DryRun) {
    # a new login picks up the docker group and the running service
    & wsl.exe --terminate $Distro | Out-Null
    $test = Invoke-Native 'wsl.exe' @('-d', $Distro, '--', 'docker', 'run', '--rm', 'hello-world')
    if ($test.Code -ne 0) { Stop-Setup "Docker Engine does not answer in ${Distro}:`n$($test.Out)" }
    Say 'Docker Engine works (hello-world).'
}

Install-VSCodeExtensions @('ms-vscode-remote.remote-wsl', 'ms-vscode-remote.remote-containers')
$wslHome = (Invoke-Native 'wsl.exe' @('-d', $Distro, '--', 'sh', '-c', 'echo $HOME')).Out
$kitInWsl = "$wslHome/$KitDir"
if ($certDirWsl) {
    Say "copy the company root certificates to $kitInWsl/local/certs (built into the dev container image)"
    $r = Invoke-Native 'wsl.exe' @('-d', $Distro, '--', 'sh', '-c', "mkdir -p '$kitInWsl/local/certs' && cp '$certDirWsl'/*.crt '$kitInWsl/local/certs/'")
    if ($r.Code -ne 0) { Stop-Setup "Copying the company root certificates to $kitInWsl/local/certs failed:`n$($r.Out)" }
} elseif ($DryRun -and $companyRoots.Count -gt 0) {
    Say "copy the company root certificates to $kitInWsl/local/certs (built into the dev container image)"
}
Say "open $kitInWsl in VS Code through WSL"
if (-not $DryRun) { $null = Invoke-Native 'code' @('--remote', "wsl+$Distro", $kitInWsl) }

Write-Output ''
Write-Output 'Next, in VS Code: click "Reopen in Container" (or F1 > Dev Containers: Reopen in Container).'
Write-Output 'The first build takes a few minutes. Then run "claude" in the VS Code terminal and log in.'
Write-Output "Keep your projects inside $Distro (for example ~/projects), not under /mnt/c, and start Claude"
Write-Output "Code in the container, not in the $Distro terminal: $Distro itself still sees your Windows drives."
Write-Output "The kit you use from now on is $kitInWsl; this copy ($Kit) is no longer needed for the container."

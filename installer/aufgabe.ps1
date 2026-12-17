# Sets up, starts, stops and removes what the installed app needs in
# Windows (E-269). Called by the installer with administrator rights.
#
#   einrichten  scheduled task "Filament Depot" (at system start, without
#               a login) and - only with -Heimnetz - a firewall rule for the port
#   starten     start the task now and wait until the app answers on -Port
#   stoppen     stop the app (before an update replaces the program)
#   entfernen   stop, then remove task and firewall rule
#
# -Probe builds everything for "einrichten" but registers nothing - that
# part needs no administrator rights, so installer/build.py can try it.
# What goes wrong is written to %PROGRAMDATA%\Filament Depot\einrichtung.log
# and ends the script with exit code 1, which the installer reports.
param(
    [Parameter(Mandatory = $true)][ValidateSet("einrichten", "starten", "stoppen", "entfernen")][string]$Aktion,
    [int]$Port = 8000,
    [switch]$Heimnetz,
    [switch]$Probe
)

$ErrorActionPreference = "Stop"

$Name = "Filament Depot"
$Programm = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Programm "python\pythonw.exe"

function Stop-FilamentApp {
    Stop-ScheduledTask -TaskName $Name -ErrorAction SilentlyContinue
    # the task ends its own process; anything left of this installation's Python goes too
    Get-CimInstance Win32_Process -Filter "Name = 'pythonw.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.ExecutablePath -eq $Python } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Seconds 1
}

function Remove-FilamentFirewallRule {
    Get-NetFirewallRule -DisplayName $Name -ErrorAction SilentlyContinue | Remove-NetFirewallRule
}

try {
switch ($Aktion) {
    "einrichten" {
        # Not "$aktion": PowerShell does not tell upper from lower case, so that
        # would be the parameter $Aktion, which only accepts the four words.
        $taskAktion = New-ScheduledTaskAction -Execute $Python -Argument ('"' + (Join-Path $Programm "filament_start.py") + '"') -WorkingDirectory $Programm
        $taskAusloeser = New-ScheduledTaskTrigger -AtStartup
        # One minute after the system start, not at once: on Peter's test PC
        # (O-93) the app started at boot hung before writing a single line,
        # while the network was not yet identified - started later by hand
        # it ran. The delay lets Windows settle (network, virus check).
        $taskAusloeser.Delay = "PT1M"
        $taskKonto = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest
        # Without these a task stops after three days and does not start on battery.
        $taskRegeln = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
            -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -StartWhenAvailable
        if ($Probe) { "Probe: Aufgabe vollstaendig beschrieben, nichts eingerichtet."; return }
        Register-ScheduledTask -TaskName $Name -Action $taskAktion -Trigger $taskAusloeser -Principal $taskKonto -Settings $taskRegeln -Force | Out-Null
        Remove-FilamentFirewallRule
        if ($Heimnetz) {
            # Every network profile, but only devices of the own subnet (E-310).
            # "Private, Domain" alone failed on Peter's test PC (O-93): Windows
            # keeps a network it has not identified yet as "Public" after
            # each start - though everything was set up right. LocalSubnet
            # keeps the internet out; in a foreign network (a laptop in a
            # cafe) its other guests could reach the app - the installer
            # says so on the page where "home network" is chosen.
            New-NetFirewallRule -DisplayName $Name -Direction Inbound -Action Allow -Protocol TCP -LocalPort $Port `
                -Profile Any -RemoteAddress LocalSubnet | Out-Null
        }
    }
    "starten" {
        Start-ScheduledTask -TaskName $Name
        # The first start takes a while (the database is created, Windows
        # checks the new program). Wait until the app answers, so the
        # installer only finishes - and opens the browser - when there is
        # something to see (Peter's first install: "not reachable" at first).
        $adresse = "http://127.0.0.1:" + $Port + "/healthz"
        $bereit = $false
        foreach ($versuch in 1..90) {
            try {
                if ((Invoke-WebRequest -UseBasicParsing -Uri $adresse -TimeoutSec 2).StatusCode -eq 200) { $bereit = $true; break }
            }
            catch { Start-Sleep -Seconds 1 }
        }
        if (-not $bereit) { throw "The app did not answer on port $Port within 90 seconds - see filament.log next to this file." }
    }
    "stoppen" { Stop-FilamentApp }
    "entfernen" {
        Stop-FilamentApp
        Unregister-ScheduledTask -TaskName $Name -Confirm:$false -ErrorAction SilentlyContinue
        Remove-FilamentFirewallRule
    }
}
}
catch {
    $ordner = Join-Path $env:PROGRAMDATA "Filament Depot"
    New-Item -ItemType Directory -Force -Path $ordner | Out-Null
    ((Get-Date -Format s) + " " + $Aktion + ": " + $_.Exception.Message + "`r`n" + $_.ScriptStackTrace) |
        Add-Content -Path (Join-Path $ordner "einrichtung.log") -Encoding UTF8
    exit 1
}

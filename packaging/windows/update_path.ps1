param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("add", "remove")]
    [string]$Action,

    [Parameter(Mandatory = $false)]
    [string]$Dir = $env:NETCHECK_INSTDIR
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($Dir)) {
    Write-Error "Target directory is empty."
    exit 1
}

$normalizedTarget = $Dir.Trim().TrimEnd('\')
$regSubKey = 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment'

$key = $null
try {
    $key = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey($regSubKey, $true)
    if ($null -eq $key) {
        Write-Error "Failed to open HKLM\$regSubKey for writing."
        exit 1
    }

    $valueNames = $key.GetValueNames()
    $hasPathValue = $valueNames -contains 'Path'

    if (-not $hasPathValue) {
        if ($Action -eq 'add') {
            $key.SetValue('Path', $normalizedTarget, [Microsoft.Win32.RegistryValueKind]::ExpandString)
        }
        exit 0
    }

    # Read with DoNotExpandEnvironmentNames so %SystemRoot% etc. stay intact
    # and values longer than NSIS's 1024-char limit are never truncated.
    $rawPath = $key.GetValue('Path', $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
    if ($null -eq $rawPath -or $rawPath -isnot [string]) {
        Write-Error "Refusing to modify System Path: existing Path value could not be read safely."
        exit 1
    }

    $entries = New-Object System.Collections.Generic.List[string]
    $alreadyPresent = $false

    foreach ($segment in ($rawPath -split ';')) {
        $trimmed = $segment.Trim()
        if ([string]::IsNullOrEmpty($trimmed)) {
            continue
        }
        if ($trimmed.TrimEnd('\') -ieq $normalizedTarget) {
            if ($Action -eq 'add') {
                if (-not $alreadyPresent) {
                    $entries.Add($trimmed)
                    $alreadyPresent = $true
                }
            }
            # On 'remove', omit all matching entries (cleans up duplicates too).
            continue
        }
        $entries.Add($trimmed)
    }

    if ($Action -eq 'add') {
        if (-not $alreadyPresent) {
            $entries.Add($normalizedTarget)
        }
        $newPath = $entries -join ';'
        if ($newPath -cne $rawPath) {
            $key.SetValue('Path', $newPath, [Microsoft.Win32.RegistryValueKind]::ExpandString)
        }
    }
    elseif ($Action -eq 'remove') {
        $newPath = $entries -join ';'
        if ($newPath -cne $rawPath) {
            $key.SetValue('Path', $newPath, [Microsoft.Win32.RegistryValueKind]::ExpandString)
        }
    }
}
finally {
    if ($null -ne $key) {
        $key.Close()
    }
}

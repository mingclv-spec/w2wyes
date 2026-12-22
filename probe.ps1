param([Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::RootElement
$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$windows = $root.FindAll([System.Windows.Automation.TreeScope]::Children,[System.Windows.Automation.Condition]::TrueCondition)
$results = @()
foreach ($window in $windows) {
  try {
    $processId = $window.Current.ProcessId
    $p = Get-Process -Id $processId -ErrorAction Stop
    $title = $window.Current.Name
    $app = if ($p.ProcessName -match '^(WeChat|Weixin|WeChatApp)' -or $title -match '^(WeChat|微信)$') {'WeChat'} elseif ($p.ProcessName -match '^WhatsApp' -or $title -match '^WhatsApp$') {'WhatsApp'} else {continue}
    $queue = New-Object 'System.Collections.Generic.Queue[object]'
    $queue.Enqueue(@($window,0))
    $types = @{}
    $patterns = @{Value=0; Text=0; Invoke=0; Selection=0; Legacy=0}
    $count = 0
    while ($queue.Count -gt 0 -and $count -lt 500) {
      $entry = $queue.Dequeue()
      $el = $entry[0]; $depth = $entry[1]
      try {
        $type = $el.Current.ControlType.ProgrammaticName
        if (-not $types.ContainsKey($type)) {$types[$type]=0}
        $types[$type]++
        foreach ($n in @('Value','Text','Invoke','Selection','Legacy')) {
          $pat = switch($n) {
            Value {[System.Windows.Automation.ValuePattern]::Pattern}
            Text {[System.Windows.Automation.TextPattern]::Pattern}
            Invoke {[System.Windows.Automation.InvokePattern]::Pattern}
            Selection {[System.Windows.Automation.SelectionPattern]::Pattern}
            Legacy {$null}
          }
          $obj = $null
          if ($null -ne $pat -and $el.TryGetCurrentPattern($pat,[ref]$obj)) {$patterns[$n]++}
        }
        $count++
        if ($depth -lt 12) {
          $child = $walker.GetFirstChild($el)
          while ($null -ne $child -and $queue.Count -lt 500) {
            $queue.Enqueue(@($child,($depth+1)))
            $child = $walker.GetNextSibling($child)
          }
        }
      } catch { continue }
    }
    $version = $null
    try {$version = $p.MainModule.FileVersionInfo.ProductVersion} catch {}
    $results += [ordered]@{app=$app; version=$version; process=$p.ProcessName; controls=$count; control_types=$types; patterns=$patterns; truncated=($count -ge 500 -or $queue.Count -gt 0)}
  } catch {continue}
}
$report = [ordered]@{format=1; windows=$results; note='No message text, window titles, usernames, phone numbers, or contact names are exported. Only matching app windows were inspected.'}
$parent = Split-Path -Parent $OutputPath
if ($parent) {New-Item -ItemType Directory -Path $parent -Force | Out-Null}
$report | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $OutputPath -Encoding UTF8

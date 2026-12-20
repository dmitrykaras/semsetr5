param(
    [string]$TextFile,
    [string]$SavePath,
    [int]$WaitSeconds = 60
)

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class G {
  public delegate bool EnumProc(IntPtr hWnd, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr lParam);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr parent, EnumProc cb, IntPtr lParam);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder sb, int max);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr hWnd, StringBuilder sb, int max);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint d, UIntPtr e);
  [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr hWnd, uint msg, IntPtr wp, IntPtr lp);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr SendMessageU(IntPtr hWnd, uint msg, IntPtr wp, string lp);
  [DllImport("user32.dll", CharSet=CharSet.Ansi)] public static extern IntPtr SendMessageA(IntPtr hWnd, uint msg, IntPtr wp, StringBuilder lp);
}
"@

function TopWindows {
    $script:wins = New-Object System.Collections.ArrayList
    $cb = [G+EnumProc]{
        param($h, $l)
        if ([G]::IsWindowVisible($h)) {
            $sb = New-Object System.Text.StringBuilder 256
            [G]::GetWindowText($h, $sb, 256) | Out-Null
            [void]$script:wins.Add([pscustomobject]@{ H = $h; T = $sb.ToString() })
        }
        return $true
    }
    [G]::EnumWindows($cb, [IntPtr]::Zero) | Out-Null
    return $script:wins
}

function Children($parent) {
    $script:kids = New-Object System.Collections.ArrayList
    $cb = [G+EnumProc]{
        param($h, $l)
        $sb = New-Object System.Text.StringBuilder 256
        [G]::GetWindowText($h, $sb, 256) | Out-Null
        $cb2 = New-Object System.Text.StringBuilder 128
        [G]::GetClassName($h, $cb2, 128) | Out-Null
        [void]$script:kids.Add([pscustomobject]@{ H = $h; T = $sb.ToString(); C = $cb2.ToString() })
        return $true
    }
    [G]::EnumChildWindows($parent, $cb, [IntPtr]::Zero) | Out-Null
    return $script:kids
}

function Wait-Window($pattern, $seconds) {
    $script:pat = $pattern
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        $w = TopWindows | Where-Object { $_.T -like $script:pat }
        if ($w) { return $w[0] }
        Start-Sleep -Milliseconds 400
    }
    return $null
}

$main = Wait-Window "GPSS World*" 5
if (-not $main) { throw "GPSS World window not found" }
[G]::SetForegroundWindow($main.H) | Out-Null
Start-Sleep -Milliseconds 500

$text = Get-Content $TextFile -Raw -Encoding utf8
Set-Clipboard -Value $text

# --- New model: Alt+F, Enter (New), Enter (Model) ---
[System.Windows.Forms.SendKeys]::SendWait("%f")
Start-Sleep -Milliseconds 700
[System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
Start-Sleep -Milliseconds 900
[System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
Start-Sleep -Milliseconds 1500

# --- find the newest Untitled Model window and paste ---
$models = Children($main.H) | Where-Object { $_.T -like "Untitled Model*" }
if (-not $models) { throw "No new model window" }
$model = $models[-1]
$edit = Children($model.H) | Where-Object { $_.C -like "*RichEdit*" } | Select-Object -First 1
if (-not $edit) { throw "No RichEdit in new model" }
[G]::SendMessage($edit.H, 0x000C, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null
Start-Sleep -Milliseconds 300
[G]::SendMessage($edit.H, 0x0302, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null
Start-Sleep -Milliseconds 800

# --- Save As: Alt+F, click "Save As..." ---
[System.Windows.Forms.SendKeys]::SendWait("%f")
Start-Sleep -Milliseconds 700
[G]::SetCursorPos(72, 146) | Out-Null
Start-Sleep -Milliseconds 200
[G]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
[G]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
Start-Sleep -Milliseconds 1200
[System.Windows.Forms.SendKeys]::SendWait($SavePath)
Start-Sleep -Milliseconds 500
[System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
Start-Sleep -Milliseconds 1500

# --- Run: Alt+C, click "Create Simulation" ---
[System.Windows.Forms.SendKeys]::SendWait("%c")
Start-Sleep -Milliseconds 700
[G]::SetCursorPos(235, 57) | Out-Null
Start-Sleep -Milliseconds 200
[G]::mouse_event(2,0,0,0,[UIntPtr]::Zero)
[G]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
Start-Sleep -Seconds 4

# wait for simulation to finish, then collect report window(s)
Start-Sleep -Seconds $WaitSeconds
$modelName = [System.IO.Path]::GetFileNameWithoutExtension($SavePath)
$reports = Children($main.H) | Where-Object { $_.T -like "*REPORT*" -and $_.T -like "*$modelName*" }
Write-Output ("report windows: " + ($reports | ForEach-Object { $_.T }) -join " || ")
foreach ($r in $reports) {
    $ed = Children($r.H) | Where-Object { $_.C -like "*RichEdit*" } | Select-Object -First 1
    if ($ed) {
        $n = [int]([G]::SendMessage($ed.H, 0x000E, [IntPtr]::Zero, [IntPtr]::Zero))
        $sb = New-Object System.Text.StringBuilder ($n + 64)
        [G]::SendMessageA($ed.H, 0x000D, [IntPtr]($n + 32), $sb) | Out-Null
        $out = [System.IO.Path]::ChangeExtension($SavePath, ".report.txt")
        $out = [System.IO.Path]::Combine([System.IO.Path]::GetDirectoryName($SavePath), "report_" + ($r.T -replace '[^A-Za-z0-9_.\-]', '_') + ".txt")
        $sb.ToString() | Out-File $out -Encoding utf8
        Write-Output ("saved report: " + $out + " len=" + $n)
    }
}

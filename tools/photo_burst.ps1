# powershell -File photo_burst.ps1 [-Seconds 120] [-Every 2] : photos of the running game window, then opens their folder.
param([int]$Seconds = 120, [double]$Every = 2)
Add-Type -AssemblyName System.Drawing
Add-Type 'using System;using System.Runtime.InteropServices;public class PB{[StructLayout(LayoutKind.Sequential)]public struct R{public int L,T,Rt,B;}[DllImport("user32.dll")]public static extern bool SetProcessDPIAware();[DllImport("user32.dll")]public static extern bool PrintWindow(IntPtr h,IntPtr dc,uint f);[DllImport("user32.dll")]public static extern bool GetClientRect(IntPtr h,out R r);}'
[void][PB]::SetProcessDPIAware()
$dir = Join-Path $PSScriptRoot ('..\build\photos\' + (Get-Date -Format 'yyyy-MM-dd_HH-mm-ss')); $dir = (New-Item -ItemType Directory -Force $dir).FullName
$t = [Diagnostics.Stopwatch]::StartNew(); $n = [int][Math]::Floor($Seconds / $Every)
for ($i = 1; $i -le $n; $i++) {
    try {
        $h = (Get-Process vodka -ErrorAction Stop | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1).MainWindowHandle
        $r = New-Object PB+R; [void][PB]::GetClientRect($h, [ref]$r)
        $b = New-Object Drawing.Bitmap $r.Rt, $r.B; $g = [Drawing.Graphics]::FromImage($b); $dc = $g.GetHdc()
        $ok = [PB]::PrintWindow($h, $dc, 3); $g.ReleaseHdc($dc); $g.Dispose()   # 3 = client area only, with 3D content
        $b.Save("$dir\{0:d2}.png" -f $i); "$i $ok $($b.Width)x$($b.Height)"; $b.Dispose()
    } catch { "$i failed: $_" }
    $wait = $i * $Every * 1000 - $t.ElapsedMilliseconds; if ($wait -gt 0) { Start-Sleep -Milliseconds $wait }
}
Start-Process explorer.exe $dir; $dir

$WshShell = New-Object -ComObject WScript.Shell
$DesktopPath = [System.Environment]::GetFolderPath('Desktop')
$Shortcut = $WshShell.CreateShortcut("$DesktopPath\Student Attendance Tracker.lnk")
$Shortcut.TargetPath = "d:\Record Tracker\run.bat"
$Shortcut.WorkingDirectory = "d:\Record Tracker"
$Shortcut.Description = "Launch Student Attendance Tracker"
$Shortcut.IconLocation = "shell32.dll, 23"
$Shortcut.Save()
Write-Host "Shortcut created on Desktop successfully!"

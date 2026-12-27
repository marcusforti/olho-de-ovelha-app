Remove-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name OlhoDeOvelha -ErrorAction SilentlyContinue
$p = Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | Where-Object { $_.CommandLine -match 'olho\.py"? (vigia|filho)' }
$p | Sort-Object { $_.CommandLine -match 'filho' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

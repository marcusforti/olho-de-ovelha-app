$py = "$HOME\.venvs\olho-de-ovelha\Scripts\pythonw.exe"
$cmd = "`"$py`" `"$PSScriptRoot\olho.py`" vigia"
Set-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name OlhoDeOvelha -Value $cmd
Start-Process $py -ArgumentList "`"$PSScriptRoot\olho.py`"", 'vigia'

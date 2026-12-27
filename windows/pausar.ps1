param([int]$Minutos = 60)
$casa = "$HOME\.olho-de-ovelha"
Set-Content "$casa\pausa" ([DateTimeOffset]::UtcNow.ToUnixTimeSeconds() + $Minutos * 60) -Encoding ascii

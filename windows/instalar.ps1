$ErrorActionPreference = 'Stop'
$raiz = Split-Path $PSScriptRoot
$venv = "$HOME\.venvs\olho-de-ovelha"
$casa = "$HOME\.olho-de-ovelha"
New-Item -ItemType Directory -Force $casa, "$raiz\modelos" | Out-Null
if (-not (Test-Path "$venv\Scripts\python.exe")) { python -m venv $venv }
& "$venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check opencv-python-headless pillow
if ($LASTEXITCODE) { throw 'pip falhou' }
$zoo = 'https://github.com/opencv/opencv_zoo/raw/main/models'
$modelos = @{ 'yunet.onnx' = "$zoo/face_detection_yunet/face_detection_yunet_2023mar.onnx"; 'sface.onnx' = "$zoo/face_recognition_sface/face_recognition_sface_2021dec.onnx" }
foreach ($m in $modelos.Keys) {
  if (-not (Test-Path "$raiz\modelos\$m")) { curl.exe -sSLf -o "$raiz\modelos\$m" $modelos[$m]; if ($LASTEXITCODE) { throw "nao baixou $m" } }
}
& "$venv\Scripts\python.exe" -c "from PIL import Image; Image.open(r'$raiz\icone\icone-1024.png').save(r'$casa\olho.ico', sizes=[(256,256),(64,64),(32,32),(16,16)])"
$sh = New-Object -ComObject WScript.Shell
$mesa = [Environment]::GetFolderPath('Desktop')
$a = $sh.CreateShortcut("$mesa\Olho de Ovelha - Cadastrar.lnk")
$a.TargetPath = "$venv\Scripts\pythonw.exe"; $a.Arguments = "`"$PSScriptRoot\olho.py`" cadastrar"; $a.IconLocation = "$casa\olho.ico"; $a.Save()
$a = $sh.CreateShortcut("$mesa\Olho de Ovelha - Pausar 1 hora.lnk")
$a.TargetPath = 'powershell.exe'; $a.Arguments = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSScriptRoot\pausar.ps1`""; $a.IconLocation = "$casa\olho.ico"; $a.Save()
'instalado'

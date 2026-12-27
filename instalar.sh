#!/bin/zsh
# Instala o Olho de Ovelha neste Mac: Python + OpenCV, modelos, app, seu nome, PIN, cadastro do rosto e início automático.
set -e
cd "$(dirname "$0")"
CASA="$HOME/.olho-de-ovelha"; mkdir -p "$CASA"
command -v swiftc >/dev/null || { echo "Instale as ferramentas da Apple: xcode-select --install"; exit 1; }
if [ ! -x "$HOME/.venvs/olho-de-ovelha/bin/python" ]; then
  echo "→ Preparando o Python (OpenCV)…"
  python3 -m venv "$HOME/.venvs/olho-de-ovelha"
  "$HOME/.venvs/olho-de-ovelha/bin/python" -m pip install -q opencv-python-headless
fi
echo "→ Montando o app…"; ./montar.sh
read "NOME?Seu nome (aparece na capa): "; [ -n "$NOME" ] && echo "$NOME" > "$CASA/nome"
while true; do
  read -s "PIN?PIN de emergência (só números, 4 ou mais): "; echo
  [[ "$PIN" =~ ^[0-9]{4,}$ ]] || { echo "Precisa ter só números, 4 ou mais."; continue; }
  read -s "PIN2?Repita o PIN: "; echo
  [ "$PIN" = "$PIN2" ] && break; echo "Os dois não batem. De novo."
done
printf %s "$PIN" | shasum -a 256 | cut -d' ' -f1 > "$CASA/pin.sha256"
echo "→ Cadastro do rosto: olhe para a câmera, sozinho, por uns 20 segundos. Permita o acesso à câmera se o Mac pedir."
open -W "$HOME/Applications/Olho de Ovelha.app" --args --cadastrar
[ -f "$CASA/rosto.npy" ] || { echo "O rosto não foi cadastrado. Rode de novo."; exit 1; }
P="$HOME/Library/LaunchAgents/com.sheep.olhodeovelha.plist"
cat > "$P" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>com.sheep.olhodeovelha</string>
<key>ProgramArguments</key><array><string>$HOME/Applications/Olho de Ovelha.app/Contents/MacOS/OlhoDeOvelha</string></array>
<key>RunAtLoad</key><true/><key>KeepAlive</key><true/>
<key>LimitLoadToSessionType</key><string>Aqua</string>
</dict></plist>
PL
launchctl bootout "gui/$(id -u)/com.sheep.olhodeovelha" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$P"
echo "✓ Pronto. Saia da frente da câmera por 10 s para ver a capa."

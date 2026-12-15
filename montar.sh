#!/bin/zsh
# Compila "Olho de Ovelha.app" em ~/Applications, com cérebro, modelos, animações e ícone dentro.
set -e
cd "$(dirname "$0")"
APP="$HOME/Applications/Olho de Ovelha.app"
RES="$APP/Contents/Resources"
[ -f modelos/yunet.onnx ] && [ -f modelos/sface.onnx ] || ./baixar-modelos.sh
mkdir -p "$APP/Contents/MacOS" "$RES"
swiftc -O -swift-version 5 OlhoDeOvelha.swift -o "$APP/Contents/MacOS/OlhoDeOvelha"
cp cerebro.py "$RES/"
rm -rf "$RES/modelos" "$RES/animacoes"
cp -R modelos animacoes "$RES/"
rm -rf "$RES/animacoes/.previas"
# ícone: icone/icone.svg -> AppIcon.icns
T=$(mktemp -d); mkdir "$T/AppIcon.iconset"
swiftc -O icone/render.swift -o "$T/render" 2>/dev/null
for s in 16 32 128 256 512; do
  "$T/render" icone/icone.svg "$T/AppIcon.iconset/icon_${s}x${s}.png" $s
  "$T/render" icone/icone.svg "$T/AppIcon.iconset/icon_${s}x${s}@2x.png" $((s*2))
done
iconutil -c icns "$T/AppIcon.iconset" -o "$RES/AppIcon.icns"
rm -rf "$T"
cat > "$APP/Contents/Info.plist" <<'PL'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>com.sheep.guardatela</string>
<key>CFBundleName</key><string>Olho de Ovelha</string>
<key>CFBundleDisplayName</key><string>Olho de Ovelha</string>
<key>CFBundleExecutable</key><string>OlhoDeOvelha</string>
<key>CFBundleIconFile</key><string>AppIcon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>LSUIElement</key><true/>
<key>NSCameraReactionEffectGesturesEnabledDefault</key><false/>
<key>NSCameraUsageDescription</key><string>O Olho de Ovelha olha a webcam para saber se é o dono na frente do Mac.</string>
</dict></plist>
PL
codesign --force --deep --sign - "$APP"
touch "$APP"
echo "montado: $APP"

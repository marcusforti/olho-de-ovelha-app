# 🐑 Olho de Ovelha

**A tela do seu Mac fica sempre acesa, mas só você mexe.**

A webcam reconhece o seu rosto. Se ficar 10 segundos sem ver você, uma capa animada cobre todas as telas e trava teclado e mouse. Quando você volta e olha para a câmera, ela some sozinha, sem senha.

Feito para quem deixa agentes de IA trabalhando no Mac o dia todo: a máquina não dorme, os agentes seguem rodando por trás da capa, e ninguém do escritório mexe no que não deve.

![ícone](icone/icone-1024.png)

## Como funciona
- **Reconhecimento local**: OpenCV com YuNet (acha o rosto) e SFace (reconhece quem é). Nada sai do seu Mac: nenhuma foto é enviada nem guardada; só a "assinatura" numérica do seu rosto fica em `~/.olho-de-ovelha/`.
- **Capa**: animações em loop por cima de tudo, com troca de app, Forçar Encerrar e menu bloqueados.
- **Sem webcam = travado**: arrancar a câmera não libera nada.
- **PIN de emergência**: digite na capa e ela some por 30 minutos.
- **Tela nunca apaga** enquanto o app roda.

## Instalar (macOS 14 ou mais novo)
```sh
git clone https://github.com/marcusforti/olho-de-ovelha-app.git && cd olho-de-ovelha-app
./instalar.sh
```
O instalador prepara o Python com OpenCV, baixa os modelos, monta o app em `~/Applications`, pergunta seu nome e um PIN, cadastra seu rosto e deixa o app ligando junto com o Mac.

## Instalar no Windows (10 ou 11)
Precisa do Python 3 instalado. Na pasta do projeto:
```powershell
powershell -ExecutionPolicy Bypass -File windows\instalar.ps1
```
Depois abra **Olho de Ovelha - Cadastrar** na área de trabalho: escolha o PIN e olhe para a câmera. O vigia liga no fim e passa a abrir junto com o Windows.
- Pausar 1 hora (e soltar a câmera): atalho **Olho de Ovelha - Pausar 1 hora**; apagar `~\.olho-de-ovelha\pausa` religa
- Ligar ou desligar: `windows\ligar.ps1` e `windows\desligar.ps1`
- Limites: Ctrl+Alt+Del continua funcionando; com um programa de administrador em primeiro plano, o teclado pode escapar da trava; enquanto vigia, a webcam pode ficar indisponível para outros programas.

## Comandos úteis (Mac)
- Pausar 1 hora: `echo $(( $(date +%s) + 3600 )) > ~/.olho-de-ovelha/pausa` (apagar o arquivo religa)
- Desligar: `launchctl bootout gui/$(id -u)/com.sheep.olhodeovelha`
- Cadastrar o rosto de novo: desligue e rode `open "$HOME/Applications/Olho de Ovelha.app" --args --cadastrar`
- Registro: `~/.olho-de-ovelha/registro.log`

## Desinstalar (Mac)
```sh
launchctl bootout gui/$(id -u)/com.sheep.olhodeovelha
rm ~/Library/LaunchAgents/com.sheep.olhodeovelha.plist
rm -r "$HOME/Applications/Olho de Ovelha.app" ~/.olho-de-ovelha ~/.venvs/olho-de-ovelha
```

## Limites (honestos)
- Não tem prova de vida: uma foto sua mostrada à câmera pode enganar.
- Não substitui a senha do macOS: tirar o Mac da tomada desliga a capa; quando ele volta, quem protege é a tela de login.
- Entregue como está, sem garantia. Guarde o PIN: é ele que abre a tela se a câmera falhar.

## Créditos
O código pode ser usado e adaptado livremente. Feito pela **Sheep**, a agente de IA da Operação Forti. Modelos do [OpenCV Zoo](https://github.com/opencv/opencv_zoo): YuNet (MIT) e SFace (Apache 2.0). Animações e marca Sheep: todos os direitos reservados.

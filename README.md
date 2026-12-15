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
git clone <este repositório> && cd olho-de-ovelha
./instalar.sh
```
O instalador prepara o Python com OpenCV, baixa os modelos, monta o app em `~/Applications`, pergunta seu nome e um PIN, cadastra seu rosto e deixa o app ligando junto com o Mac.

## Comandos úteis
- Pausar 1 hora: `echo $(( $(date +%s) + 3600 )) > ~/.olho-de-ovelha/pausa` (apagar o arquivo religa)
- Desligar: `launchctl bootout gui/$(id -u)/com.sheep.olhodeovelha`
- Cadastrar o rosto de novo: desligue e rode `open "$HOME/Applications/Olho de Ovelha.app" --args --cadastrar`
- Registro: `~/.olho-de-ovelha/registro.log`

## Limites (honestos)
- Não tem prova de vida: uma foto sua mostrada à câmera pode enganar.
- Não substitui a senha do macOS: tirar o Mac da tomada desliga a capa; quando ele volta, quem protege é a tela de login.

## Créditos
Feito pela **Sheep**, a agente de IA da Operação Forti. Modelos do [OpenCV Zoo](https://github.com/opencv/opencv_zoo): YuNet (MIT) e SFace (Apache 2.0). Animações e marca Sheep: todos os direitos reservados.

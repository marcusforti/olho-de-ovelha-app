"""Reconhece o rosto do dono nos quadros que o app Olho de Ovelha manda.

Protocolo (stdin binário): 4 bytes big-endian com o tamanho + largura, altura e bytes por linha (4 bytes cada) + pixels BGRA.
Resposta (stdout, uma linha por quadro): "EU 0.62", "OUTRO 0.21" ou "NINGUEM".
Modo cadastro: `cerebro.py cadastrar` guarda os rostos em ~/.olho-de-ovelha/rosto.npy.
"""
import os
import struct
import sys

import cv2
import numpy as np

cv2.setNumThreads(1)  # uma linha de trabalho só: menos RAM e CPU

AQUI = os.path.dirname(os.path.abspath(__file__))
CASA = os.path.expanduser("~/.olho-de-ovelha")
ROSTO = os.path.join(CASA, "rosto.npy")
LIMIAR = 0.42  # similaridade de cosseno (SFace recomenda 0.363; um pouco mais rígido)
AMOSTRAS = 30

detector = cv2.FaceDetectorYN.create(os.path.join(AQUI, "modelos/yunet.onnx"), "", (320, 320), 0.85)
reconhecedor = cv2.FaceRecognizerSF.create(os.path.join(AQUI, "modelos/sface.onnx"), "")


def ler_quadro():
    cabeca = sys.stdin.buffer.read(4)
    if len(cabeca) < 4:
        return None
    (n,) = struct.unpack(">I", cabeca)
    dados = sys.stdin.buffer.read(n)
    w, h, linha = struct.unpack(">III", dados[:12])
    bgra = np.frombuffer(dados, np.uint8, count=linha * h, offset=12).reshape(h, linha // 4, 4)[:, :w]
    return cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR)


def rostos(img):
    h, w = img.shape[:2]
    detector.setInputSize((w, h))
    _, achados = detector.detect(img)
    if achados is None:
        return []
    saida = []
    for f in achados:
        alinhado = reconhecedor.alignCrop(img, f)
        v = reconhecedor.feature(alinhado).flatten()
        saida.append(v / np.linalg.norm(v))
    return saida


def responder(texto):
    sys.stdout.write(texto + "\n")
    sys.stdout.flush()


def cadastrar():
    os.makedirs(CASA, exist_ok=True)
    guardados = []
    while len(guardados) < AMOSTRAS:
        img = ler_quadro()
        if img is None:
            break
        achados = rostos(img)
        if len(achados) == 1:
            guardados.append(achados[0])
            responder(f"OK {len(guardados)}/{AMOSTRAS}")
        else:
            responder(f"AJUSTE {len(achados)} rostos")
    if len(guardados) >= AMOSTRAS:
        np.save(ROSTO, np.array(guardados))
        responder("PRONTO")


def vigiar():
    if not os.path.exists(ROSTO):
        responder("SEMCADASTRO")
        return
    meu = np.load(ROSTO)
    while True:
        img = ler_quadro()
        if img is None:
            break
        achados = rostos(img)
        if not achados:
            responder("NINGUEM")
            continue
        melhor = max(float(np.max(meu @ v)) for v in achados)
        responder(f"{'EU' if melhor >= LIMIAR else 'OUTRO'} {melhor:.2f}")


if __name__ == "__main__":
    cadastrar() if sys.argv[1:] == ["cadastrar"] else vigiar()

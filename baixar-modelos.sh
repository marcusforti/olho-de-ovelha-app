#!/bin/zsh
# Modelos do OpenCV Zoo: YuNet (MIT) acha o rosto, SFace (Apache 2.0) reconhece quem é.
set -e
cd "$(dirname "$0")"; mkdir -p modelos
curl -sSLf -o modelos/yunet.onnx https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
curl -sSLf -o modelos/sface.onnx https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx
echo "modelos baixados"

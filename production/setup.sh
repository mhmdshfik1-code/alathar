#!/usr/bin/env bash
# تجهيز أدوات إنتاج «الأثر» في أي جلسة سحابية جديدة. بيتشغّل مرة واحدة.
# محتاج في الشبكة: huggingface.co و us.aws.cdn.hf.co (موجودين في بيئة «الأثر — بنك الأحاديث»).
set -e
export HF_HUB_DISABLE_XET=1
V=${ATHAR_VENV:-$HOME/athar-venv}
python3 -m venv "$V" && . "$V/bin/activate"
pip install -q piper-tts faster-whisper torch transformers safetensors edge-tts
M=/mnt/project-files/production/models
[ -f $M/kareem.onnx ] || curl -sL -o $M/kareem.onnx https://huggingface.co/rhasspy/piper-voices/resolve/7e394cbe8861b97c4b4bccbae60f2ce57dcd916f/ar/ar_JO/kareem/medium/ar_JO-kareem-medium.onnx
[ -f $M/kareem.onnx.json ] || curl -sL -o $M/kareem.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/7e394cbe8861b97c4b4bccbae60f2ce57dcd916f/ar/ar_JO/kareem/medium/ar_JO-kareem-medium.onnx.json
python3 -c "from faster_whisper import WhisperModel; WhisperModel('large-v3',device='cpu',compute_type='int8')"
python3 -c "from faster_whisper import WhisperModel; WhisperModel('mobiuslabsgmbh/faster-whisper-large-v3-turbo',device='cpu',compute_type='int8')" || true  # فحص الريل النهائي
python3 -c "from transformers import Wav2Vec2ForCTC; Wav2Vec2ForCTC.from_pretrained('rufaelfekadu/diactc-wav2vec2-clartts')"
echo "جاهز. فعّل: . $V/bin/activate && export HF_HUB_DISABLE_XET=1"

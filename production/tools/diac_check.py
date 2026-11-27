"""المرحلة 2 من فحص النطق: الحركات اللي اتنطقت فعلاً مقابل تشكيل البنك.
الموديل: rufaelfekadu/diactc-wav2vec2-clartts (رخصة MIT، متدرب على ClArTTS فصحى كلاسيكية).
الموديل بيطلع حروف + حركات من الصوت. بنطابق الحروف، وبنقارن حركة كل حرف متطابق.
- حرف آخر الكلمة قبل وقف (علامة ترقيم أو آخر النص) مش بيتقارن: الوقف بالسكون صحيح.
- الحرف اللي مالوش تشكيل في البنك مش بيتقارن، ولا «إ».
- آخر الكلمة لو اتنطق ساكن = وقف، مش غلط. لكن لو اتنطق بحركة تانية = غلط.
- الحرف اللي على حافة منطقة حروف مش متطابقة مش بيتقارن (المحاذاة هناك مش موثوقة).
أي فرق في حركة = diac_ok False."""
import os, re, difflib, pathlib
import numpy as np
MODEL = os.environ.get('DIACTC_MODEL', 'rufaelfekadu/diactc-wav2vec2-clartts')
HAR = set('ًٌٍَُِّْ')
LET = re.compile('[ء-ي]')
_m = None

def _load():
    global _m
    if _m is None:
        import torch
        from transformers import Wav2Vec2ForCTC, Wav2Vec2FeatureExtractor
        import json
        from huggingface_hub import hf_hub_download
        p = MODEL if os.path.isdir(MODEL) else None
        vocab = json.load(open(os.path.join(p, 'vocab.json') if p else hf_hub_download(MODEL, 'vocab.json')))
        model = Wav2Vec2ForCTC.from_pretrained(MODEL).eval()
        fe = Wav2Vec2FeatureExtractor.from_pretrained(MODEL)
        _m = (torch, model, fe, {v: k for k, v in vocab.items()})
    return _m

def heard_diacritized(path):
    from pron_check import load16k
    torch, model, fe, inv = _load()
    x = fe(load16k(path), sampling_rate=16000, return_tensors='pt').input_values
    with torch.inference_mode():
        ids = model(x).logits[0].argmax(-1).tolist()
    out, prev = [], None
    for i in ids:
        if i != prev and i != 0:
            t = inv[i]
            out.append(' ' if t == '|' else ('' if t.startswith('<') else t))
        prev = i
    return re.sub(r'\s+', ' ', ''.join(out)).strip()

def units(text):
    """[(حرف، حركاته، وقف بعده؟)] — الوقف = آخر حرف في كلمة بعدها ترقيم أو آخر النص."""
    res = []
    toks = re.findall(r'[ء-ي][ً-ْٰ]*|[.،,:;؛!?؟]|\s+', text)
    for t in toks:
        if LET.match(t):
            res.append([t[0], ''.join(sorted(c for c in t[1:] if c in HAR)), False, False])
        elif t.strip() and res:
            res[-1][2] = True  # وقف
        elif not t.strip() and res:
            res[-1][3] = True  # آخر الكلمة
    if res: res[-1][2] = True
    return res

def _base(c):
    return {'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا', 'ى': 'ي', 'ة': 'ه', 'ؤ': 'و', 'ئ': 'ي'}.get(c, c)

def diac_compare(path, expected_spoken):
    heard = heard_diacritized(path)
    e, h = units(expected_spoken), units(heard)
    sm = difflib.SequenceMatcher(None, [_base(u[0]) for u in e], [_base(u[0]) for u in h], autojunk=False)
    diffs, compared = [], 0
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            eu, hu = e[blk.a + k], h[blk.b + k]
            if not eu[1] or eu[2] or k == 0 or k == blk.size - 1:
                continue  # بلا حركة / وقف / على حافة منطقة مش متطابقة (المحاذاة مش موثوقة)
            if eu[0] == 'إ' or (eu[3] and not hu[1]):
                continue  # «إ» كسرتها في شكل الحرف + حركة آخر كلمة اتسكّنت = وقف مش غلط (الحركة الغلط بتتمسك)
            compared += 1
            if eu[1] != hu[1]:
                ctx = ''.join(u[0] + u[1] for u in e[max(0, blk.a + k - 3): blk.a + k + 3])
                diffs.append({'pos': blk.a + k, 'letter': eu[0], 'expected': eu[1], 'heard': hu[1], 'context': ctx})
    matched = sum(b.size for b in sm.get_matching_blocks())
    return {'heard_diac': heard, 'diac_compared': compared, 'diac_diffs': diffs,
            'diac_letter_coverage': round(matched / max(1, len(e)), 3),
            'diac_ok': not diffs and (len(e) - matched) <= max(1, int(0.1 * len(e)))}  # جمل قصيرة: حرف واحد مش متطابق مسموح (حافة الوقف)

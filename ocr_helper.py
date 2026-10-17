import io
import re
from PIL import Image, ImageOps, ImageEnhance

_OCR_CACHE = {}

def _preprocess_image(image_bytes: bytes) -> Image.Image:
    """增強驗證碼圖片對比度以提升辨識準確率"""
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    enhancer = ImageEnhance.Contrast(img)
    return enhancer.enhance(1.5)

def solve_captcha(image_bytes: bytes) -> str:
    """
    辨識 5 碼圖形驗證碼（具備模型記憶體快取，避免重複載入耗時）。
    依序嘗試 ddddocr、PaddleOCR、EasyOCR，若皆無法辨識則返回空字串讓使用者人工補登。
    """
    code = ""

    # 1. 優先嘗試極速輕量 ddddocr (若已安裝)
    try:
        import ddddocr
        if "ddddocr" not in _OCR_CACHE:
            _OCR_CACHE["ddddocr"] = ddddocr.DdddOcr(show_ad=False)
        raw_text = _OCR_CACHE["ddddocr"].classification(image_bytes)
        code = re.sub(r'[^a-zA-Z0-9]', '', str(raw_text))
        if len(code) == 5:
            return code
    except Exception:
        pass

    # 2. 嘗試使用 PaddleOCR (快取模型實例)
    try:
        from paddleocr import PaddleOCR
        import numpy as np
        if "paddle" not in _OCR_CACHE:
            _OCR_CACHE["paddle"] = PaddleOCR(use_angle_cls=False, lang="en", show_log=False)
        image = _preprocess_image(image_bytes)
        img_np = np.array(image)
        result = _OCR_CACHE["paddle"].ocr(img_np, cls=False)
        if result and len(result) > 0 and result[0]:
            raw_text = "".join([line[1][0] for line in result[0] if line and len(line) > 1])
            code = re.sub(r'[^a-zA-Z0-9]', '', raw_text)
            if len(code) == 5:
                return code
    except Exception:
        pass

    # 3. 嘗試使用 EasyOCR (快取模型實例)
    try:
        import easyocr
        import numpy as np
        if "easyocr" not in _OCR_CACHE:
            _OCR_CACHE["easyocr"] = easyocr.Reader(['en'], verbose=False)
        image = _preprocess_image(image_bytes)
        img_np = np.array(image)
        res = _OCR_CACHE["easyocr"].readtext(img_np)
        if res:
            raw_text = "".join([item[1] for item in res])
            code = re.sub(r'[^a-zA-Z0-9]', '', raw_text)
            if len(code) == 5:
                return code
    except Exception:
        pass

    return code

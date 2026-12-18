"""影片海报由服务端验证并重新编码，数据库只保存公开路径。"""

import re
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from flask import current_app
from PIL import Image, ImageOps

MAX_BYTES = 5 * 1024 * 1024
PREFIX = "/static/uploads/posters/"
FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}


def poster_dir():
    return Path(current_app.static_folder) / "uploads" / "posters"


def save_poster(upload):
    if upload is None or not upload.filename:
        return None
    kind = FORMATS.get(Path(upload.filename).suffix.lower())
    if not kind:
        raise ValueError("请选择 JPG、PNG 或 WebP 格式的海报。")
    raw = upload.stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("海报大小不能超过 5 MB。")
    try:
        with Image.open(BytesIO(raw), formats=[kind]) as picture:
            if picture.width * picture.height > 20_000_000:
                raise ValueError("海报像素不能超过 2000 万，请先缩小图片。")
            if getattr(picture, "is_animated", False):
                raise ValueError("请选择静态海报。")
            picture.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
            image = ImageOps.exif_transpose(picture)
            image.thumbnail((800, 1200), Image.Resampling.LANCZOS)
            encoded = BytesIO()
            image.save(encoded, format="WEBP", quality=88)
    except (Image.DecompressionBombError, OSError, SyntaxError, OverflowError) as exc:
        raise ValueError("图片损坏或与扩展名不符，请重新选择海报。") from exc
    name = uuid4().hex + ".webp"
    folder = poster_dir()
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / name).open("xb") as out:
        out.write(encoded.getbuffer())
    return PREFIX + name


def discard_poster(url):
    # 只清理上传模块自己产生的文件，绝不删除预置海报或用户原图。
    if url and re.fullmatch(re.escape(PREFIX) + r"[0-9a-f]{32}\.webp", url):
        try:
            (poster_dir() / url.removeprefix(PREFIX)).unlink(missing_ok=True)
        except OSError:
            current_app.logger.warning("未能清理海报 %s", url, exc_info=True)

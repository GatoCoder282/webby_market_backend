"""Adapter Cloudinary con mock del SDK (Parte 3, B1). Sin llamadas reales."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from src.shared.domain.exceptions import StorageError
from src.shared.infrastructure.storage.cloudinary_adapter import CloudinaryStorageAdapter


def _adapter() -> CloudinaryStorageAdapter:
    return CloudinaryStorageAdapter(cloud_name="c", api_key="k", api_secret="s")


async def test_upload_devuelve_url_y_public_id():
    with patch(
        "cloudinary.uploader.upload",
        return_value={"secure_url": "https://res.cloudinary.com/x/y.webp", "public_id": "y"},
    ) as m:
        stored = await _adapter().upload(
            content=b"bytes-img", filename="foto.png", folder="webby/t/productos"
        )
    assert stored.url == "https://res.cloudinary.com/x/y.webp"
    assert stored.public_id == "y"
    # Sube como imagen, formato webp, en la carpeta del tenant.
    kwargs = m.call_args.kwargs
    assert kwargs["resource_type"] == "image"
    assert kwargs["format"] == "webp"
    assert kwargs["folder"] == "webby/t/productos"


async def test_upload_falla_lanza_storage_error():
    with patch("cloudinary.uploader.upload", side_effect=RuntimeError("boom")):
        with pytest.raises(StorageError):
            await _adapter().upload(content=b"x", filename="f.png")


async def test_delete_llama_destroy():
    with patch("cloudinary.uploader.destroy") as m:
        await _adapter().delete("public-id-123")
    m.assert_called_once_with("public-id-123")

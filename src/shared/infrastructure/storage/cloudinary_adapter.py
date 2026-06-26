"""Adapter real de storage sobre Cloudinary (capa infrastructure).

Implementa el port StorageService. El SDK de Cloudinary es síncrono (usa requests),
así que cada llamada se corre en un hilo con asyncio.to_thread para no bloquear el
event loop. Ante cualquier fallo se lanza StorageError (excepción de dominio → 502).

Docs: https://cloudinary.com/documentation/upload_images
"""

from __future__ import annotations

import asyncio

import cloudinary
import cloudinary.uploader

from src.shared.application.ports.storage_service import StorageService, StoredFile
from src.shared.domain.exceptions import StorageError


class CloudinaryStorageAdapter(StorageService):
    def __init__(self, *, cloud_name: str, api_key: str, api_secret: str) -> None:
        cloudinary.config(
            cloud_name=cloud_name,
            api_key=api_key,
            api_secret=api_secret,
            secure=True,
        )

    async def upload(
        self, *, content: bytes, filename: str, folder: str | None = None
    ) -> StoredFile:
        try:
            result = await asyncio.to_thread(
                cloudinary.uploader.upload,
                content,  # el SDK acepta el byte array directamente
                folder=folder,
                resource_type="image",
                format="webp",  # normaliza a webp para optimizar
            )
        except Exception as exc:  # noqa: BLE001 — el SDK lanza varias clases
            raise StorageError(f"Error subiendo a Cloudinary: {exc}") from exc
        return StoredFile(url=result["secure_url"], public_id=result["public_id"])

    async def delete(self, public_id: str) -> None:
        try:
            await asyncio.to_thread(cloudinary.uploader.destroy, public_id)
        except Exception as exc:  # noqa: BLE001
            raise StorageError(f"Error eliminando en Cloudinary: {exc}") from exc

"""Adapter de storage no-op para Parte 2 (capa infrastructure).

Cumple el port StorageService sin subir nada real. El adapter de Cloudinary se
implementa en Parte 3. Útil para inyección en tests y para no romper el wiring.
"""

from __future__ import annotations

from src.shared.application.ports.storage_service import StorageService, StoredFile


class NoopStorageService(StorageService):
    async def upload(
        self, *, content: bytes, filename: str, folder: str | None = None
    ) -> StoredFile:
        ruta = f"{folder + '/' if folder else ''}{filename}"
        return StoredFile(url=f"https://storage.local/noop/{ruta}", public_id=ruta)

    async def delete(self, public_id: str) -> None:
        return None

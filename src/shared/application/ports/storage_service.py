"""Port: almacenamiento de archivos/imágenes (capa application).

En Parte 2 se deja la interfaz definida + un adapter no-op. El adapter real
(Cloudinary) se implementa en Parte 3. Las imágenes de producto en Parte 2 se
registran por URL directa, así que este port aún no se usa en los flujos.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class StoredFile:
    url: str
    public_id: str | None = None


class StorageService(ABC):
    @abstractmethod
    async def upload(
        self, *, content: bytes, filename: str, folder: str | None = None
    ) -> StoredFile: ...

    @abstractmethod
    async def delete(self, public_id: str) -> None: ...

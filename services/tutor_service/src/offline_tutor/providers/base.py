from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import TutorGenerationInput, TutorResponse


class ProviderError(RuntimeError):
    pass


class TutorProvider(ABC):
    name: str

    @abstractmethod
    def generate(self, payload: TutorGenerationInput) -> TutorResponse:
        raise NotImplementedError

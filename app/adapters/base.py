
from __future__ import annotations
from abc import ABC, abstractmethod

class DiagnosticAdapter(ABC):
    name="generic"
    read_only=True

    @abstractmethod
    def connect(self): ...
    @abstractmethod
    def disconnect(self): ...
    @abstractmethod
    def identify(self)->dict: ...
    @abstractmethod
    def read_dtcs(self)->list[dict]: ...
    @abstractmethod
    def read_measurements(self)->list[dict]: ...

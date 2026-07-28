
from __future__ import annotations
import os
from dataclasses import dataclass

@dataclass(frozen=True)
class SafetyPolicy:
    read_only: bool
    allow_clear_dtc: bool
    allow_active_tests: bool
    allow_coding: bool
    allow_flashing: bool

    @classmethod
    def from_env(cls):
        truth=lambda k,d="false": os.getenv(k,d).lower()=="true"
        return cls(
            read_only=truth("READ_ONLY","true"),
            allow_clear_dtc=truth("ALLOW_CLEAR_DTC"),
            allow_active_tests=truth("ALLOW_ACTIVE_TESTS"),
            allow_coding=truth("ALLOW_CODING"),
            allow_flashing=truth("ALLOW_FLASHING"),
        )

    def assert_safe(self):
        if not self.read_only:
            raise RuntimeError("Production build requires READ_ONLY=true.")
        forbidden = [
            ("ALLOW_CLEAR_DTC", self.allow_clear_dtc),
            ("ALLOW_ACTIVE_TESTS", self.allow_active_tests),
            ("ALLOW_CODING", self.allow_coding),
            ("ALLOW_FLASHING", self.allow_flashing),
        ]
        enabled=[name for name,value in forbidden if value]
        if enabled:
            raise RuntimeError("Unsafe features are enabled: "+", ".join(enabled))

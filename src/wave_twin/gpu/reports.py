"""CPU-only bounded access to recorded benchmark summaries."""

from pydantic import Field, FiniteFloat

from wave_twin.contracts import Contract
from wave_twin.paths import PROJECT_ROOT


class BenchmarkPoint(Contract):
    label: str
    work_items: int = Field(ge=0)
    cpu_ms: FiniteFloat = Field(ge=0)
    cuda_ms: FiniteFloat = Field(ge=0)
    kernel_ms: FiniteFloat = Field(ge=0)
    transfer_ms: FiniteFloat = Field(ge=0)
    device_bytes: int = Field(ge=0)
    mismatches: int = Field(ge=0)
    full_calls: int | None = None
    speedup: FiniteFloat | None = None


class BenchmarkReport(Contract):
    id: str
    kind: str
    device: str
    source: str
    limitations: list[str]
    points: list[BenchmarkPoint] = Field(max_length=240)


class BenchmarkLibrary(Contract):
    reports: list[BenchmarkReport] = Field(max_length=32)


def library():
    folder = PROJECT_ROOT / "docs/phase6"
    paths = sorted(
        [
            *folder.glob("*/dashboard.json"),
            *(PROJECT_ROOT / "docs/phase8").glob("*/dashboard.json"),
        ],
        reverse=True,
    )[:32]
    return BenchmarkLibrary(
        reports=[
            BenchmarkReport.model_validate_json(p.read_text(encoding="utf-8"))
            for p in paths
            if p.stat().st_size < 512 * 1024
        ]
    )

"""Versioned programming exam manifests; execution adapters are separate."""
from types import MappingProxyType

EXAMS = MappingProxyType({
    "python-v1": ("syntax", "nominal", "empty", "boundary", "invalid", "regression"),
    "cpp-v1": ("compile", "nominal", "boundary", "invalid", "memory_safety", "regression"),
    "csharp-v1": ("compile", "nominal", "null", "boundary", "exceptions", "regression"),
    "javascript-v1": ("syntax", "nominal", "empty", "boundary", "async_errors", "regression"),
    "typescript-v1": ("strict_compile", "nominal", "boundary", "invalid", "async_errors", "regression"),
    "sql-v1": ("nominal", "empty", "null", "duplicates", "parameterization", "isolation"),
})

def evaluate(exam_id, outcomes):
    from runtime_app.academy_assessment import assess
    return assess(EXAMS[exam_id], outcomes)

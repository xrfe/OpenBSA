"""Immutable feature descriptions; implementations remain in their own modules."""
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping


@dataclass(frozen=True)
class ControlSpec:
    key: str
    owner: str
    unit: str | None = None
    property: str = "value"
    default: Any = None


@dataclass(frozen=True)
class ParameterBinding:
    key: str
    parameter: str
    scale: float


@dataclass(frozen=True)
class ModelSpec:
    key: str
    factory_method: str
    thermal: bool
    degradation: bool
    mechanics: bool
    electrolyte: bool
    cost: str


@dataclass(frozen=True)
class DegradationSpec:
    key: str
    label: str
    bindings: tuple[tuple[str, str], ...]
    options: tuple[tuple[str, object], ...] = ()


@dataclass(frozen=True)
class ResultSpec:
    key: str
    source: str
    model_family: str
    transformation: str = "identity"


@dataclass(frozen=True)
class FeatureRegistry:
    """Validated snapshot assembled once by the composition layer.

    No arbitrary import paths, discovery, mutable global registration or code
    supplied by model output/settings. Ordering is part of UI compatibility.
    """
    revision: str
    controls: Mapping[str, ControlSpec]
    models: Mapping[str, ModelSpec]
    degradations: Mapping[str, DegradationSpec]
    groups: Mapping[str, tuple[str, ...]]
    results: tuple[ResultSpec, ...]
    parameters: tuple[ParameterBinding, ...] = ()

    def __post_init__(self):
        for name in ("controls", "models", "degradations", "groups"):
            object.__setattr__(self, name, MappingProxyType(dict(getattr(self, name))))
        object.__setattr__(self, "groups", MappingProxyType({key: tuple(value) for key, value in self.groups.items()}))
        object.__setattr__(self, "results", tuple(self.results))
        object.__setattr__(self, "parameters", tuple(self.parameters))
        for key, spec in self.controls.items():
            if key != spec.key:
                raise ValueError("Control identity does not match registry key")
        for name, keys in self.groups.items():
            if len(keys) != len(set(keys)) or set(keys) - self.controls.keys():
                raise ValueError(f"Invalid control group: {name}")
        identities = [(r.model_family, r.key) for r in self.results]
        if len(identities) != len(set(identities)):
            raise ValueError("Duplicate result source in a model family")

    def fields(self, group: str) -> tuple[str, ...]:
        return self.groups[group]

    def result_sources(self, family: str, **context) -> dict[str, str]:
        return {r.key: r.source.format(**context) if context else r.source
                for r in self.results if r.model_family == family}


def compose_options(features):
    """Reject contradictory options; domain policy resolves intentional coupling."""
    options = {}
    for feature in features:
        for name, value in feature.options:
            if name in options and options[name] != value:
                raise ValueError(f"Conflicting model option: {name}")
            options[name] = value
    return options

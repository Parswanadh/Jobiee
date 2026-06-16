from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Context:
    config: dict = field(default_factory=dict)
    data: dict = field(default_factory=dict)


class Stage(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        ...

    def should_run(self, config: dict) -> bool:
        stages = config.get("stages", [])
        return not stages or self.name in stages

    @abstractmethod
    def run(self, ctx: Context) -> None:
        ...


class Pipeline:
    def __init__(self, stages: list[Stage], config: dict):
        """Initialize pipeline with filtered stages and config dict."""
        self._stages = [s for s in stages if s.should_run(config)]
        self._config = config

    def run(self) -> Context:
        """Run all stages sequentially, returning final Context."""
        ctx = Context(config=self._config)
        for stage in self._stages:
            print(f"[Pipeline] {stage.name}")
            stage.run(ctx)
        return ctx

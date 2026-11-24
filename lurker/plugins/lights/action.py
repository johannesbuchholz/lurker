import re
from typing import Any, Collection

import onnxruntime as ort
from tokenizers.tokenizers import Tokenizer

from src import log
from . import intents, text
from .embedding import Embedder, best_match
from .light import Light
from .models import Describable, light_descriptions

ALL_PATTERN = re.compile(
    r"\b(?:all|alle|allen|allem|aller|alles|allesamt|sämtliche\w*|everything)\b",
    re.IGNORECASE,
)
SINGULAR_PATTERN = re.compile(r"\w*(?:lampe|licht|lamp|light|leuchte)\b", re.IGNORECASE)
LIGHT_NOUN_PATTERN = re.compile(r"\w*(?:lampe|licht|lamp|light|leucht)\w*", re.IGNORECASE)


def _single_target(instruction: str) -> bool:
    if ALL_PATTERN.search(instruction):
        return False
    heads = LIGHT_NOUN_PATTERN.findall(instruction)
    return len(heads) == 1 and SINGULAR_PATTERN.search(heads[0]) is not None


class ActionGenerator:
    _logger = log.new_logger(__qualname__)

    def __init__(self, model_path: str, initial_state: dict[str, Any]):
        self._logger = log.new_logger(self.__class__.__name__)
        if len(initial_state) < 1:
            self._logger.warning("No state given ActionGenerator!")
        self._embedder: Embedder = Embedder(
            tokenizer=Tokenizer.from_file(f"{model_path}/tokenizer.json"),
            session=ort.InferenceSession(f"{model_path}/model_O4.onnx", providers=["CPUExecutionProvider"])
        )

    def generate_lights(self, instruction: str, state: dict[str, Any]) -> Collection[Light]:
        lights = [v for v in state.values() if isinstance(v, Light)]
        names = self._select_targets(instruction, [light.name for light in lights])
        if names is None:
            self._logger.info(f"No target lights in instruction: '{instruction}'")
            return []
        affected = [light for light in lights if light.name in names]
        new_lights = intents.guess_intent_and_apply(instruction, affected, self._embedder)
        if new_lights is None:
            self._logger.info(f"No intent matched for instruction: '{instruction}'")
            return []
        return list(new_lights)

    def _select_targets(self, instruction: str, available_lights: Collection[str]) -> list[str] | None:
        """Return the lights the instruction targets, or None when the instruction names no target.

        NOTE: matching relies on light name tokens appearing in the instruction text. This only works
        when light names and the instruction share the same language; cross-language qualifiers
        (e.g. German "küche" vs English light name "Kitchen") are not detected.
        """
        names = list(available_lights)
        if not names:
            return None
        scope = text.select_names_by_query(instruction, names)
        single = _single_target(instruction)
        if not scope:
            if not single:
                return None
            target = self._semantic_target(instruction, names)
            return [target] if target is not None else None
        return scope[:1] if single else scope

    def _semantic_target(self, instruction: str, names: Collection[str]) -> str | None:
        items = [Describable(name=name, descriptions=light_descriptions(name)) for name in names]
        matches = best_match(items, self._embedder, instruction, top_n=1)
        return matches[0].name if matches else None

from pathlib import Path

import pytest

from lights.action import ActionGenerator
from lights.embedding import resolve_embedding_model_path
from lights.light import Light, State
from lights.models import SCENES

MODEL_PATH = resolve_embedding_model_path(str(Path(__file__).resolve().parents[1] / "lurker"))

LIGHT_NAMES = [
    "Living Room Entry",
    "Living Room Couch",
    "Living Room Ceiling",
    "Living Room Table",
    "Living Room Desk",
    "Kitchen",
    "Floor 1",
    "Floor 2",
    "Bedroom Ceiling",
    "Bedroom Nightstand Alex",
    "Bedroom Nightstand Jenny",
]

LIGHT_NAMES_DE = [
    "Wohnzimmer Lampe",
    "Schreibtisch Lampe",
    "Schlafzimmer Licht",
    "Wohnzimmer Eingang",
    "Wohnzimmer Couch",
    "Wohnzimmer Decke",
    "Wohnzimmer Tisch",
    "Wohnzimmer Schreibtisch",
    "Küche",
    "Etage 1",
    "Etage 2",
    "Schlafzimmer Decke",
    "Schlafzimmer Nachttisch Alex",
    "Schlafzimmer Nachttisch Jenny",
]

LIVING_ROOM = {name for name in LIGHT_NAMES if name.startswith("Living Room")}
WOHNZIMMER = {name for name in LIGHT_NAMES_DE if name.startswith("Wohnzimmer")}
NIGHTSTANDS = {"Schlafzimmer Nachttisch Alex", "Schlafzimmer Nachttisch Jenny"}


def _state(names: list[str]) -> dict[str, Light]:
    return {
        str(i): Light(id=str(i), name=name, state=State(on=True, bri=50))
        for i, name in enumerate(names, start=1)
    }


@pytest.fixture(scope="module")
def generator() -> ActionGenerator:
    return ActionGenerator(model_path=MODEL_PATH, initial_state=_state(LIGHT_NAMES))


class TestSelectTargets:
    def test_all_without_scope_refused(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("Turn all lights off", LIGHT_NAMES) is None

    def test_single_name(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("Turn the kitchen light off", LIGHT_NAMES) == ["Kitchen"]

    def test_unscoped_plural_refused(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("Turn the lights on", LIGHT_NAMES) is None

    def test_ambient_without_target_refused(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("Make it brighter", LIGHT_NAMES) is None

    def test_unrelated_refused(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("What time is it", LIGHT_NAMES) is None

    def test_empty_light_set_refused(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("Dim the light", []) is None

    def test_singular_without_scope_picks_one(self, generator: ActionGenerator) -> None:
        names = generator._select_targets("Dim the light", LIGHT_NAMES)
        assert names is not None
        assert len(names) == 1

    def test_singular_room_scope_picks_one(self, generator: ActionGenerator) -> None:
        names = generator._select_targets("Turn the living room light off", LIGHT_NAMES)
        assert names is not None
        assert len(names) == 1
        assert names[0] in LIVING_ROOM

    def test_german_all_without_scope_refused(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("Schalte alle Lichter an", LIGHT_NAMES_DE) is None

    def test_german_compound_singular(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("Schalte die couchlampe auf 80%", LIGHT_NAMES_DE) == ["Wohnzimmer Couch"]

    def test_german_compound_room_singular(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("Schalte die wohnzimmerlampe auf 80%", LIGHT_NAMES_DE) == ["Wohnzimmer Lampe"]

    def test_german_room_all(self, generator: ActionGenerator) -> None:
        assert set(generator._select_targets("Schalte alle Lampen im Wohnzimmer auf 80%", LIGHT_NAMES_DE)) == WOHNZIMMER

    def test_multiple_named_targets(self, generator: ActionGenerator) -> None:
        names = generator._select_targets("Schalte die couchlampe und die tischlampe auf 80%", LIGHT_NAMES_DE)
        assert set(names or []) == {"Wohnzimmer Couch", "Wohnzimmer Tisch"}

    def test_generic_light_in_combined_instruction_stays_single(self, generator: ActionGenerator) -> None:
        names = generator._select_targets("Schalte das Licht an und mach die Musik leiser", LIGHT_NAMES_DE)
        assert names is not None
        assert len(names) == 1

    def test_plural_light_noun_is_not_single(self, generator: ActionGenerator) -> None:
        assert set(generator._select_targets("Schalte die Lampen im Wohnzimmer an", LIGHT_NAMES_DE)) == WOHNZIMMER

    def test_named_plural_group_targets_all(self, generator: ActionGenerator) -> None:
        assert set(generator._select_targets("Schalte beide Nachttische an", LIGHT_NAMES_DE)) == NIGHTSTANDS

    def test_count_does_not_limit_scope(self, generator: ActionGenerator) -> None:
        names = generator._select_targets("Schalte zwei Lampen im Wohnzimmer an", LIGHT_NAMES_DE)
        assert set(names) == WOHNZIMMER

    def test_plural_compound_targets_all(self, generator: ActionGenerator) -> None:
        assert set(generator._select_targets("Schalte drei Nachttischlampen an", LIGHT_NAMES_DE)) == NIGHTSTANDS

    def test_singular_article_picks_one(self, generator: ActionGenerator) -> None:
        names = generator._select_targets("Schalte eine Nachttischlampe an", LIGHT_NAMES_DE)
        assert names is not None
        assert len(names) == 1

    def test_brightness_with_scoped_target(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("Schalte die wohnzimmerlampe auf 80 Prozent", LIGHT_NAMES_DE) == [
            "Wohnzimmer Lampe"
        ]

    def test_brightness_without_marker_with_scoped_target(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("Schalte die wohnzimmerlampe auf 80", LIGHT_NAMES_DE) == [
            "Wohnzimmer Lampe"
        ]

    def test_scoped_scene_targets_room(self, generator: ActionGenerator) -> None:
        assert set(generator._select_targets("Movie night in the living room", LIGHT_NAMES)) == LIVING_ROOM

    def test_digit_in_name_targets_itself(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("Schalte Etage 2 an", LIGHT_NAMES_DE) == ["Etage 2"]

    def test_all_with_unmatched_qualifier_refused(self, generator: ActionGenerator) -> None:
        assert generator._select_targets("turn on all lights in the guest room", LIGHT_NAMES) is None

    def test_digit_names_are_all_targeted(self, generator: ActionGenerator) -> None:
        assert set(generator._select_targets("turn off 1 and 2", LIGHT_NAMES)) == {"Floor 1", "Floor 2"}

    def test_german_digit_names_are_all_targeted(self, generator: ActionGenerator) -> None:
        assert set(generator._select_targets("schalte Etage 1 und 2 aus", LIGHT_NAMES_DE)) == {"Etage 1", "Etage 2"}


class TestEndToEnd:
    def test_generate_lights_off(self, generator: ActionGenerator) -> None:
        actions = generator.generate_lights("Turn the kitchen light off", _state(LIGHT_NAMES))
        assert len(actions) == 1
        assert actions[0].id == "6"
        assert actions[0].name == "Kitchen"
        assert actions[0].state == State(on=False)

    def test_singular_targets_one_light(self, generator: ActionGenerator) -> None:
        actions = generator.generate_lights("Make the light blue", _state(LIGHT_NAMES))
        assert len(actions) == 1
        assert actions[0].state == State(on=True, hue=240, sat=100, bri=70)

    def test_generic_dim_targets_one_light(self, generator: ActionGenerator) -> None:
        actions = generator.generate_lights("Dim the light", _state(LIGHT_NAMES))
        assert len(actions) == 1
        assert actions[0].state == State(on=True, bri=25)

    def test_ambient_without_target_refused(self, generator: ActionGenerator) -> None:
        assert generator.generate_lights("Make it brighter", _state(LIGHT_NAMES)) == []

    def test_warm_without_target_refused(self, generator: ActionGenerator) -> None:
        assert generator.generate_lights("Make it warm", _state(LIGHT_NAMES)) == []

    def test_unscoped_on_refused(self, generator: ActionGenerator) -> None:
        assert generator.generate_lights("Turn the lights on", _state(LIGHT_NAMES)) == []

    def test_unscoped_scene_refused(self, generator: ActionGenerator) -> None:
        assert generator.generate_lights("Movie night", _state(LIGHT_NAMES)) == []

    def test_scoped_scene_targets_room(self, generator: ActionGenerator) -> None:
        actions = generator.generate_lights("Movie night in the living room", _state(LIGHT_NAMES))
        assert {action.name for action in actions} == LIVING_ROOM
        assert all(action.state == SCENES[0].state for action in actions)

    def test_absolute_brightness_kitchen(self, generator: ActionGenerator) -> None:
        actions = generator.generate_lights("Turn the kitchen light to 60 percent", _state(LIGHT_NAMES))
        assert len(actions) == 1
        assert actions[0].name == "Kitchen"
        assert actions[0].state == State(on=True, bri=60)

    def test_absolute_brightness_all_in_room(self, generator: ActionGenerator) -> None:
        actions = generator.generate_lights("Turn all living room lights to 35%", _state(LIGHT_NAMES))
        assert len(actions) == len(LIVING_ROOM)
        assert all(a.state == State(on=True, bri=35) for a in actions)

    def test_bedside_lamp_single(self, generator: ActionGenerator) -> None:
        actions = generator.generate_lights("turn on the bedside lamp", _state(LIGHT_NAMES))
        assert len(actions) == 1
        assert actions[0].state == State(on=True)

    def test_cozy_reading_light_single(self, generator: ActionGenerator) -> None:
        actions = generator.generate_lights("Cozy reading light", _state(LIGHT_NAMES))
        assert len(actions) == 1
        assert actions[0].state == SCENES[4].state

    def test_movie_phrase_rejected(self, generator: ActionGenerator) -> None:
        assert generator.generate_lights("That movie was great", _state(LIGHT_NAMES)) == []

    def test_unrelated_noop(self, generator: ActionGenerator) -> None:
        assert generator.generate_lights("What time is it", _state(LIGHT_NAMES)) == []

    def test_german_compound_brightness(self, generator: ActionGenerator) -> None:
        actions = generator.generate_lights("Schalte die couchlampe auf 80%", _state(LIGHT_NAMES_DE))
        assert len(actions) == 1
        assert actions[0].name == "Wohnzimmer Couch"
        assert actions[0].state == State(on=True, bri=80)

    def test_german_room_brightness(self, generator: ActionGenerator) -> None:
        actions = generator.generate_lights("Schalte alle Lampen im Wohnzimmer auf 80%", _state(LIGHT_NAMES_DE))
        assert {action.name for action in actions} == WOHNZIMMER
        assert all(action.state == State(on=True, bri=80) for action in actions)

    def test_german_both_nightstands_on(self, generator: ActionGenerator) -> None:
        actions = generator.generate_lights("Schalte beide Nachttische an", _state(LIGHT_NAMES_DE))
        assert {action.name for action in actions} == NIGHTSTANDS
        assert all(action.state == State(on=True) for action in actions)

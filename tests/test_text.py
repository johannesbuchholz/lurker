from lights.text import select_names_by_query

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


class TestInQuestion:
    def test_exact_name_token(self) -> None:
        assert select_names_by_query("turn the kitchen light off", LIGHT_NAMES) == ["Kitchen"]

    def test_name_token_in_sentence(self) -> None:
        assert select_names_by_query("dim the table light", LIGHT_NAMES) == ["Living Room Table"]

    def test_group_by_room_token(self) -> None:
        assert set(select_names_by_query("all lights on in the living room", LIGHT_NAMES)) == {
            name for name in LIGHT_NAMES if name.startswith("Living Room")
        }

    def test_unrelated_returns_nothing(self) -> None:
        assert select_names_by_query("what time is it", LIGHT_NAMES) == []

    def test_empty_query(self) -> None:
        assert select_names_by_query("", LIGHT_NAMES) == []

    def test_german_compound_prefix(self) -> None:
        assert select_names_by_query("schalte die couchlampe auf 80%", LIGHT_NAMES_DE) == ["Wohnzimmer Couch"]

    def test_german_compound_room(self) -> None:
        assert set(select_names_by_query("schalte die wohnzimmerlampe auf 80%", LIGHT_NAMES_DE)) == {
            name for name in LIGHT_NAMES_DE if name.startswith("Wohnzimmer")
        }

    def test_specific_compound_beats_room(self) -> None:
        assert select_names_by_query("schalte die deckenlampe im wohnzimmer ein", LIGHT_NAMES_DE) == ["Wohnzimmer Decke"]

    def test_suffix_containment_is_not_a_hit(self) -> None:
        assert set(select_names_by_query("schalte beide nachttische an", LIGHT_NAMES_DE)) == {
            "Schlafzimmer Nachttisch Alex",
            "Schlafzimmer Nachttisch Jenny",
        }

    def test_reverse_containment_is_not_a_hit(self) -> None:
        names = select_names_by_query("turn the living room lights off", LIGHT_NAMES)
        assert "Bedroom Light" not in names
        assert set(names) == {name for name in LIGHT_NAMES if name.startswith("Living Room")}

    def test_digit_token_is_not_prefix_matched(self) -> None:
        assert select_names_by_query("turn 15 lights on", ["Floor 1"]) == []

    def test_order_by_similarity(self) -> None:
        names = select_names_by_query("schalte die wohnzimmerlampe auf 80%", LIGHT_NAMES_DE)
        assert names[0] == "Wohnzimmer Lampe"

    def test_equal_scores_keep_input_order(self) -> None:
        assert select_names_by_query("turn alpha on", ["Alpha Light", "Alpha Lamp"]) == ["Alpha Light", "Alpha Lamp"]

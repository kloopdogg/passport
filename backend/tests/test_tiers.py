import pytest
from app.tiers import get_tier


@pytest.mark.parametrize("count,expected_tier,expected_name", [
    (0,  1, "Newcomer"),
    (1,  2, "Traveler"),
    (4,  2, "Traveler"),
    (5,  3, "Explorer"),
    (9,  3, "Explorer"),
    (10, 4, "Adventurer"),
    (19, 4, "Adventurer"),
    (20, 5, "Pathfinder"),
    (34, 5, "Pathfinder"),
    (35, 6, "Architect"),
    (99, 6, "Architect"),
])
def test_tier_thresholds(count, expected_tier, expected_name):
    result = get_tier(count)
    assert result["tier"] == expected_tier
    assert result["name"] == expected_name


def test_newcomer_has_next_tier():
    result = get_tier(0)
    assert result["next_tier"] is not None
    assert result["next_tier"]["name"] == "Traveler"
    assert result["next_tier"]["min_stamps"] == 1


def test_max_tier_has_no_next():
    result = get_tier(35)
    assert result["next_tier"] is None


def test_tier_boundary_at_each_threshold():
    thresholds = [0, 1, 5, 10, 20, 35]
    names = ["Newcomer", "Traveler", "Explorer", "Adventurer", "Pathfinder", "Architect"]
    for stamps, name in zip(thresholds, names):
        assert get_tier(stamps)["name"] == name


def test_one_below_boundary():
    # One below each threshold (except 0) should still be previous tier
    cases = [(4, "Traveler"), (9, "Explorer"), (19, "Adventurer"), (34, "Pathfinder")]
    for stamps, name in cases:
        assert get_tier(stamps)["name"] == name

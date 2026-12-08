from data_generator.generate import generate


def test_same_seed_same_data():
    assert generate(bookings=200) == generate(bookings=200)


def test_different_seed_changes_data():
    assert generate(bookings=200, seed=1) != generate(bookings=200, seed=2)


def test_all_emails_use_reserved_domain():
    travelers = generate(bookings=50)["travelers"]
    assert all(row["email"].endswith(".example.com") for row in travelers)


def test_manifest_matches_rows():
    data = generate(bookings=500)
    ids = [row["booking_item_id"] for row in data["booking_items"]]
    manifest = data["manifest"]
    assert len(ids) == manifest["bronze_item_rows"]
    assert len(ids) - len(set(ids)) == manifest["injected_duplicates"] > 0

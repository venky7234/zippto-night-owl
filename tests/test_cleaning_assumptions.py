def test_city_aliases():
    from src.run_pipeline import norm_city
    assert norm_city("BLR") == "Bengaluru"
    assert norm_city("Bombay") == "Mumbai"
    assert norm_city("Hyd") == "Hyderabad"

from bao_gia import PricingService, QuoteCache


def test_different_vehicles_same_distance():
    service = PricingService()
    cache = QuoteCache(service)
    bike_price = cache.quote(5.2, "Bike")
    car_price = cache.quote(5.2, "Car")
    assert bike_price == 35400
    assert car_price == 90700
    assert bike_price != car_price
    assert service.calls == 2
    assert cache.size() == 2


def test_rounding_to_one_decimal():
    service = PricingService()
    cache = QuoteCache(service)
    p1 = cache.quote(5.2, "Bike")
    p2 = cache.quote(5.24, "Bike")
    p3 = cache.quote(5.8, "Bike")
    assert p1 == 35400
    assert p2 == 35400
    assert p3 == 37900
    assert service.calls == 2
    assert cache.size() == 2


def test_cache_hit_repeated_calls():
    service = PricingService()
    cache = QuoteCache(service)
    for _ in range(1000):
        assert cache.quote(5.2, "Car") == 90700
    assert service.calls == 1
    assert cache.size() == 1


def test_reset_clears_cache_for_surge():
    service = PricingService()
    cache = QuoteCache(service)
    assert cache.quote(5.2, "Car") == 90700
    service.surge = 1.5
    cache.reset()
    assert cache.size() == 0
    assert cache.quote(5.2, "Car") == 136100
    assert cache.size() == 1
    assert service.calls == 2

from core.models import Signal, ComparisonResult

def test_models():
    s = Signal(name="X", bmk="B1", module="M1", typec="DI", channel="01")
    assert s.name == "X"
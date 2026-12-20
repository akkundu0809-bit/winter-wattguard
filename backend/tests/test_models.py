from app.simulation.seed_data import build_sample_hostels


def test_sample_hostels_structure():
    hostels = build_sample_hostels()
    assert len(hostels) == 3
    for h in hostels:
        assert len(h.circuits) == 4
        assert len(h.appliances) == 8
        c1 = h.circuits[0]
        assert round(c1.rated_capacity_va, 1) == 3680.0

from datetime import datetime, timedelta

import pytest

from domain.strategies.pris_beregner_strategi import (
    SidsteMinutTillaegStrategi,
    StandardPrisStrategi,
    TidligBookingRabatStrategi,
    vaelg_pris_strategi,
)


def test_standard_pris_strategi():
    strategi = StandardPrisStrategi()
    pris = strategi.beregn_pris(500.0, datetime(2026, 6, 1), datetime(2026, 6, 10))
    assert pris == 500.0


def test_tidlig_booking_rabat_med_rabat():
    strategi = TidligBookingRabatStrategi()
    # 20 dage før eventet (mere end 14 dage)
    pris = strategi.beregn_pris(500.0, datetime(2026, 5, 1), datetime(2026, 5, 21))
    assert pris == 400.0  # 20% rabat af 500


def test_tidlig_booking_rabat_uden_rabat():
    strategi = TidligBookingRabatStrategi()
    # Kun 2 dage før eventet (under 14 dage)
    pris = strategi.beregn_pris(500.0, datetime(2026, 5, 19), datetime(2026, 5, 21))
    assert pris == 500.0


def test_tidlig_booking_graensevaerdi_praecis_14_dage():
    strategi = TidligBookingRabatStrategi()
    event = datetime(2026, 5, 21, 20, 0)
    assert strategi.beregn_pris(100, event - timedelta(days=14), event) == 80
    assert strategi.beregn_pris(100, event - timedelta(days=13, hours=23), event) == 100


def test_sidste_minut_tillaeg():
    strategi = SidsteMinutTillaegStrategi()
    event = datetime(2026, 5, 21, 20, 0)
    assert strategi.beregn_pris(100, event - timedelta(hours=2), event) == 110
    assert strategi.beregn_pris(100, event - timedelta(days=2), event) == 100


def test_vaelg_pris_strategi_fra_konfiguration():
    assert isinstance(vaelg_pris_strategi("early_bird"), TidligBookingRabatStrategi)
    with pytest.raises(ValueError, match="Ukendt prisstrategi"):
        vaelg_pris_strategi("gratis")

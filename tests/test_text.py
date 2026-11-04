"""Numbers on the screen: decimals with a comma, plurals, and the two scales of the interval."""
import pytest

from app.gui import text as x


def test_decimals_and_thousands_are_written_the_brazilian_way():
    assert x.decimal(10) == "10,0"
    assert x.thousands(1234567) == "1.234.567"


@pytest.mark.parametrize("ms", [1, 2, 5, 10, 37, 100, 250, 1000, 5000, 10000])
def test_the_slider_and_the_interval_go_back_and_forth(ms):
    assert x.ms_from_slider(x.slider_from_ms(ms)) == x.nice_ms(ms)


def test_every_tenfold_step_gets_the_same_room_on_the_slider():
    assert x.slider_from_ms(1) == 0.0
    assert x.slider_from_ms(10) == pytest.approx(0.25)
    assert x.slider_from_ms(100) == pytest.approx(0.5)
    assert x.slider_from_ms(10_000) == 1.0


def test_the_slider_ends_are_1_ms_and_10_s():
    assert x.ms_from_slider(0) == 1
    assert x.ms_from_slider(1) == 10_000
    assert x.ms_from_slider(-3) == 1


def test_intervals_are_rounded_to_steps_a_person_would_pick():
    assert x.nice_ms(37.4) == 37
    assert x.nice_ms(247) == 245
    assert x.nice_ms(2468) == 2450
    assert x.nice_ms(10 ** 9) == x.MAX_MS


def test_f7_and_f8_always_move_and_stay_in_range():
    assert x.faster(100) == 80
    assert x.slower(100) == 125
    assert x.faster(2) == 1
    assert x.faster(1) == 1
    assert x.slower(1) == 2
    assert x.slower(x.MAX_MS) == x.MAX_MS


@pytest.mark.parametrize("ms,text", [(1, "1 ms"), (999, "999 ms"), (1000, "1 s"), (1500, "1,5 s"),
                                     (60_000, "1 min"), (150_000, "2 min 30 s")])
def test_the_interval_reads_in_its_own_unit(ms, text):
    assert x.interval_text(ms) == text


@pytest.mark.parametrize("ms,per_cycle,mouse,text", [
    (100, 1, True, "10,0 cliques/s"),
    (100, 3, True, "30,0 cliques/s"),
    (100, 3, False, "10,0 ciclos/s"),
    (2500, 1, True, "1 clique a cada 2,5 s"),
    (2500, 2, True, "2 cliques a cada 2,5 s"),
])
def test_the_rate_says_clicks_or_cycles_and_how_often(ms, per_cycle, mouse, text):
    assert x.rate_text(ms, per_cycle, mouse) == text


def test_the_badge_clock_is_short():
    assert (x.short_clock(12.9), x.short_clock(725), x.short_clock(3725)) == ("0:12", "12:05", "1:02:05")


def test_the_clock_and_the_counts():
    assert x.clock(3725) == "01:02:05"
    counts = {"clicks": 1, "keys": 3, "moves": 1200, "wheels": 1}
    assert x.counts_text(counts) == "1 clique · 3 teclas · 1.200 movimentos"
    assert x.counts_text(counts, wheels=True).endswith("1 giro da roda")

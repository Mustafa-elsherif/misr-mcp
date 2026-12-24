from misr import cli


def test_estimate_in_arabic(capsys):
    assert cli.main(["estimate", "القاهرة", "--kwp", "3"]) == 0
    out = capsys.readouterr().out
    assert "Al Qahirah" in out and "kWh a year" in out and "Not a quote" in out


def test_estimate_json_and_settings(capsys):
    assert cli.main(["estimate", "Luxor", "--tilt", "12", "--facing", "east", "--json"]) == 0
    out = capsys.readouterr().out
    assert '"tilt": 10' in out and '"facing": "east"' in out


def test_compare_lists_all_27(capsys):
    assert cli.main(["compare", "--sort", "population"]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 28 and lines[1].startswith("Al Jizah")


def test_unknown_governorate_is_an_error_not_a_traceback(capsys):
    assert cli.main(["estimate", "Narnia"]) == 2
    assert "did you mean" in capsys.readouterr().err

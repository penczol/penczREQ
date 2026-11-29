from request_app.security import normalize_username, validate_password, validate_username


def test_username_rules():
    assert normalize_username("  Anna.Nowak ") == "anna.nowak"
    assert validate_username("anna-nowak") is None
    assert validate_username("za krótki") is not None


def test_password_policy_v02():
    assert validate_password("DlugieHaslo2026") is None
    assert validate_password("Krotkie1A") is not None
    assert validate_password("same-malelitery-2026") is not None
    assert validate_password("SAME-WIELKIE-2026") is not None
    assert validate_password("BezCyfryHaslo") is not None
    assert validate_password("PolskieHasło2026") is not None
    assert validate_password("Specjalne!Haslo2026") is None


def test_init_admin_keeps_password_validation_details_off_console(monkeypatch, capsys):
    from request_app import cli

    sample = "example-input"
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt: sample)
    monkeypatch.setattr(cli, "validate_password", lambda value, **kwargs: f"Rejected: {value}")

    assert cli.init_admin("example-admin") == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "15–128" in output.err
    assert sample not in output.err and "Rejected" not in output.err

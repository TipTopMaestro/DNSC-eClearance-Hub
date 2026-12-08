import sys

import pytest

from scripts.sign_import import main

from app.security.manifests import (
    read_manifest,
    verify_manifest,
    get_office_key
)


@pytest.mark.parametrize(
    "office,filename",
    [
        ("LIBRARY", "library.xml"),
        ("ACCOUNTING", "accounting.csv")
    ]
)
def test_sign_new_export(
    tmp_path,
    monkeypatch,
    signed_manifest,
    library_export,
    accounting_export,
    office,
    filename
):

    data = (
        library_export()
        if office == "LIBRARY"
        else accounting_export()
    )

    source = tmp_path / filename
    source.write_bytes(data)

    monkeypatch.setenv(
        f"EXCHANGE_KEY_{office}",
        get_office_key(office).decode("utf-8")
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "sign_import",
            str(source),
            office
        ]
    )

    main()

    sidecar = tmp_path / (
        filename + ".manifest.json"
    )

    original = sidecar.read_bytes()

    manifest = read_manifest(original)

    result = verify_manifest(
        data,
        manifest,
        filename
    )

    assert result["office"] == office
    assert result["record_count"] == 1

    # A subsequent signing attempt must not overwrite.
    with pytest.raises(SystemExit) as error:

        main()

    assert error.value.code == 1

    assert sidecar.read_bytes() == original


def test_public_demo_key_cannot_sign(
    tmp_path,
    monkeypatch,
    accounting_export
):

    source = tmp_path / "accounting.csv"

    source.write_bytes(
        accounting_export()
    )

    monkeypatch.setenv(
        "EXCHANGE_KEY_ACCOUNTING",
        "it312-starter-demo-key-change-me"
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "sign_import",
            str(source),
            "ACCOUNTING"
        ]
    )

    with pytest.raises(SystemExit) as error:

        main()

    assert error.value.code == 1

    assert not (
        tmp_path / "accounting.csv.manifest.json"
    ).exists()

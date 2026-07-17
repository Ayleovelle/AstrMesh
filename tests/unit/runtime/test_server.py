from pathlib import Path

import pytest

from astrmesh.auth.policy import authorize
from astrmesh.eventgrid.commands import PUBLISH_EVENT
from astrmesh.runtime.server import default_local_publisher, serve


def test_default_publisher_is_granted_only_configured_areas() -> None:
    publisher = default_local_publisher(["B_ZONE"], environment="PRODUCTION")

    assert authorize(
        publisher, area="B_ZONE", action=PUBLISH_EVENT, environment="PRODUCTION"
    ).allowed
    assert not authorize(
        publisher, area="C_ZONE", action=PUBLISH_EVENT, environment="PRODUCTION"
    ).allowed
    assert not authorize(
        publisher, area="B_ZONE", action="CONFIGURE_SYSTEM", environment="PRODUCTION"
    ).allowed


def test_serve_refuses_non_loopback_host(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="loopback"):
        serve(db_path=tmp_path / "runtime.db", areas=["B_ZONE"], host="0.0.0.0")

"""Tests for Bonus B1: StickyRouter canary session stickiness and abort draining."""

from lab.canary import StickyRouter


def test_existing_session_stays_sticky_when_percent_increases():
    router = StickyRouter(salt="test-salt")
    # Find a session with bucket in [5, 25): stable at 5%, would flip to canary at 25% if not sticky.
    sid = next(f"sess-{i}" for i in range(1000) if 5 <= router.bucket(f"sess-{i}") < 25)

    router.set_percent(5)
    assert router.assign(sid) == "stable"

    router.set_percent(25)
    assert router.assign(sid) == "stable"

    router.set_percent(100)
    assert router.assign(sid) == "stable"

    # Once the ticket closes, a new session with the same id follows the current percent.
    router.end_session(sid)
    assert router.assign(sid) == "canary"


def test_existing_canary_stays_sticky_when_percent_decreases():
    router = StickyRouter(salt="test-salt")
    sid = next(f"sess-{i}" for i in range(1000) if 25 <= router.bucket(f"sess-{i}") < 50)

    router.set_percent(50)
    assert router.assign(sid) == "canary"

    router.set_percent(10)
    assert router.assign(sid) == "canary"


def test_abort_routes_new_sessions_to_stable_and_returns_sorted_canary_drain_list():
    router = StickyRouter(salt="test-salt")
    router.set_percent(50)

    canary_sids = []
    stable_sids = []
    for i in range(40):
        sid = f"ticket-{i:02d}"
        cohort = router.assign(sid)
        if cohort == "canary":
            canary_sids.append(sid)
        else:
            stable_sids.append(sid)

    assert canary_sids and stable_sids
    drained = router.abort()
    assert drained == sorted(canary_sids)
    assert router.aborted is True
    assert router.canary_percent == 0

    # Existing canary sessions stay sticky until closed so active conversations don't flip mid-flight.
    for sid in canary_sids:
        assert router.assign(sid) == "canary"

    # Every new session after abort goes to stable even if its bucket is 0.
    new_low_bucket = next(f"new-{i}" for i in range(1000) if router.bucket(f"new-{i}") == 0)
    assert router.assign(new_low_bucket) == "stable"

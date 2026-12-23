#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

import ldap3
import pytest

SERVICE = ("cn=svc,dc=example,dc=org", "svc-password")
ALICE_DN = {
    "rfc2307": "uid=alice,ou=people,dc=example,dc=org",
    "ad": "CN=Alice A,OU=People,dc=example,dc=org",
}
only_rfc2307 = pytest.mark.parametrize("schema", ["rfc2307"])
only_ad = pytest.mark.parametrize("schema", ["ad"])


@pytest.fixture(params=["rfc2307", "ad"])
def schema(request):
    return request.param


@pytest.fixture
def people(directory):
    directory.add_user("alice", "alice-pw", display_name="Alice A")
    directory.add_user("bob", "bob-pw")
    directory.add_user("carol", "carol-pw")
    directory.add_group("staff", ["alice", "bob"])
    directory.add_group("dev", ["alice"])
    return directory


def find(srv, name):
    with srv.ldap_connection(*SERVICE) as conn:
        return srv.ldap_find_user(conn, name)


def test_find_user(srv, people, schema):
    dn, uid, display_name, group_filter, group_attribute = find(srv, "alice")
    assert dn == ALICE_DN[schema]
    assert uid == "alice"
    assert display_name == "Alice A"
    if schema == "ad":
        assert group_filter == "(&(objectClass=group)(member=CN=Alice A,OU=People,dc=example,dc=org))"
        assert group_attribute == "sAMAccountName"
    else:
        assert group_filter == "(&(objectClass=posixGroup)(memberUid=alice))"
        assert group_attribute == "cn"


def test_name_in_another_case_gives_the_stored_name(srv, people):
    assert find(srv, "ALICE")[1] == "alice"


def test_unknown_user(srv, people):
    assert find(srv, "nobody") is None


@only_rfc2307
def test_display_name_falls_back_to_cn_then_uid(srv, directory):
    directory.add_user("carol", "pw", cn="Carol C")
    directory.add_user("dave", "pw")
    assert find(srv, "carol")[2] == "Carol C"
    assert find(srv, "dave")[2] == "dave"


@only_ad
def test_display_name_falls_back_to_uid(srv, directory):
    directory.add_user("dave", "pw")
    assert find(srv, "dave")[2] == "dave"


@only_rfc2307
def test_locked_account_is_not_found(srv, directory):
    directory.add_user("alice", "pw", locked=True)
    assert find(srv, "alice") is None


@only_ad
@pytest.mark.parametrize("flags", [514, 66050])
def test_disabled_account_is_not_found(srv, directory, flags):
    directory.add_user("alice", "pw", flags=flags)
    assert find(srv, "alice") is None


@only_ad
@pytest.mark.parametrize("flags", [512, 66048])
def test_enabled_account_is_found(srv, directory, flags):
    # 66048 is a normal account whose password never expires
    directory.add_user("alice", "pw", flags=flags)
    assert find(srv, "alice")[1] == "alice"


@pytest.mark.parametrize("name", ["*", "ali*", "*lice", "a*", "(", ")", "alice)(uid=bob", "alice)(|(uid=*", "\\", "alice\\2a"])
def test_special_characters_find_nobody(srv, people, name):
    assert find(srv, name) is None


@pytest.mark.parametrize("name", ["o'brien", "ops(1)", "star*"])
def test_special_characters_of_a_real_name_are_found_as_text(srv, people, name):
    people.add_user(name, "pw")
    people.add_user("bystander", "pw")
    assert find(srv, name)[1] == name


def test_groups_are_sorted(srv, people):
    _, _, _, group_filter, group_attribute = find(srv, "alice")
    with srv.ldap_connection(*SERVICE) as conn:
        assert srv.ldap_groups(conn, group_filter, group_attribute) == ["dev", "staff"]


def test_groups_of_another_member_are_not_mixed_in(srv, people):
    _, _, _, group_filter, group_attribute = find(srv, "bob")
    with srv.ldap_connection(*SERVICE) as conn:
        assert srv.ldap_groups(conn, group_filter, group_attribute) == ["staff"]


def test_no_group(srv, people):
    _, _, _, group_filter, group_attribute = find(srv, "carol")
    with srv.ldap_connection(*SERVICE) as conn:
        assert srv.ldap_groups(conn, group_filter, group_attribute) == []


@only_ad
def test_groups_of_a_dn_with_parentheses(srv, directory):
    directory.add_user("smith", "pw", display_name="Smith (IT)")
    directory.add_group("it", ["smith"])
    assert srv.ldap_authenticate("smith", "pw") == ("smith", "Smith (IT)", ["it"])


def test_good_login(srv, people, schema):
    assert srv.ldap_authenticate("alice", "alice-pw") == ("alice", "Alice A", ["dev", "staff"])
    # The service account looks up, then the user proves the password
    assert people.calls == [SERVICE, (ALICE_DN[schema], "alice-pw")]


def test_login_with_spaces_around_the_name(srv, people):
    assert srv.ldap_authenticate("  alice ", "alice-pw")[0] == "alice"


def test_login_with_the_name_in_another_case(srv, people):
    assert srv.ldap_authenticate("ALICE", "alice-pw") == ("alice", "Alice A", ["dev", "staff"])


def test_login_of_a_name_with_special_characters(srv, people):
    people.add_user("o'brien", "pw")
    assert srv.ldap_authenticate("o'brien", "pw")[0] == "o'brien"


def test_wrong_password(srv, people, schema):
    assert srv.ldap_authenticate("alice", "bob-pw") is None
    assert people.calls == [SERVICE, (ALICE_DN[schema], "bob-pw")]


def test_unknown_user_does_not_try_a_bind(srv, people):
    assert srv.ldap_authenticate("nobody", "pw") is None
    assert people.calls == [SERVICE]


def test_special_characters_do_not_log_in(srv, people):
    assert srv.ldap_authenticate("*", "alice-pw") is None
    assert srv.ldap_authenticate("ali*", "alice-pw") is None
    assert people.calls == [SERVICE, SERVICE]


@only_rfc2307
def test_locked_account_does_not_log_in(srv, directory):
    directory.add_user("alice", "alice-pw", locked=True)
    assert srv.ldap_authenticate("alice", "alice-pw") is None
    # Refused before any bind with the user password
    assert directory.calls == [SERVICE]


@only_ad
def test_disabled_account_does_not_log_in(srv, directory):
    directory.add_user("alice", "alice-pw", locked=True)
    assert srv.ldap_authenticate("alice", "alice-pw") is None
    assert directory.calls == [SERVICE]


def test_empty_password_opens_no_connection(srv, people):
    # Sent to the server, an empty password would be an anonymous bind that succeeds
    assert srv.ldap_authenticate("alice", "") is None
    assert people.calls == []


@pytest.mark.parametrize("name", ["", " ", "  \t "])
def test_blank_name_opens_no_connection(srv, people, name):
    assert srv.ldap_authenticate(name, "alice-pw") is None
    assert people.calls == []


def test_no_directory_configured(srv, people, monkeypatch):
    monkeypatch.setattr(srv, "LDAP_HOST", "")
    assert srv.ldap_authenticate("alice", "alice-pw") is None
    assert people.calls == []


def test_directory_down_is_an_error_not_a_refusal(srv, people):
    people.down = True
    with pytest.raises(ldap3.core.exceptions.LDAPException):
        srv.ldap_authenticate("alice", "alice-pw")


def test_directory_lost_after_the_lookup_is_an_error_not_a_refusal(srv, people):
    # The service lookup works, the bind of the user does not
    people.down_after = 1
    with pytest.raises(ldap3.core.exceptions.LDAPException):
        srv.ldap_authenticate("alice", "alice-pw")


def test_wrong_service_password_is_an_error_not_a_refusal(srv, people, monkeypatch):
    monkeypatch.setattr(srv, "LDAP_BIND_PASSWORD", "wrong")
    with pytest.raises(ldap3.core.exceptions.LDAPException):
        srv.ldap_authenticate("alice", "alice-pw")


def test_refresh(srv, people):
    assert srv.ldap_refresh("alice") == ("alice", "Alice A", ["dev", "staff"])
    # Read again with the service account only: there is no password
    assert people.calls == [SERVICE]


def test_refresh_sees_a_new_group(srv, people):
    people.add_group("ops", ["alice"])
    assert srv.ldap_refresh("alice")[2] == ["dev", "ops", "staff"]


def test_refresh_of_an_unknown_user(srv, people):
    assert srv.ldap_refresh("nobody") is None


@only_rfc2307
def test_refresh_of_a_locked_account(srv, directory):
    directory.add_user("alice", "pw", locked=True)
    assert srv.ldap_refresh("alice") is None


@only_ad
def test_refresh_of_a_disabled_account(srv, directory):
    directory.add_user("alice", "pw", locked=True)
    assert srv.ldap_refresh("alice") is None


def test_refresh_with_the_directory_down(srv, people):
    people.down = True
    with pytest.raises(ldap3.core.exceptions.LDAPException):
        srv.ldap_refresh("alice")


def test_connection_options(srv, monkeypatch):
    seen = {}

    def server(*args, **kwargs):
        seen["server"] = (args, kwargs)
        return "the-server"

    def connection(*args, **kwargs):
        seen["connection"] = (args, kwargs)
        return "the-connection"

    monkeypatch.setattr(srv, "LDAP_HOST", "ldap.test")
    monkeypatch.setattr(srv, "LDAP_PORT", 636)
    monkeypatch.setattr(ldap3, "Server", server)
    monkeypatch.setattr(ldap3, "Connection", connection)
    assert srv.ldap_connection("cn=a", "pw") == "the-connection"
    server_args, server_options = seen["server"]
    assert server_args == ("ldap.test",)
    assert server_options["port"] == 636
    assert server_options["connect_timeout"] == 5
    # No schema read: on AD it is megabytes at each bind
    assert server_options["get_info"] == ldap3.NONE
    connection_args, connection_options = seen["connection"]
    assert connection_args == ("the-server",)
    assert connection_options["user"] == "cn=a"
    assert connection_options["password"] == "pw"
    # Without auto_bind the user bind would never happen and any password would pass
    assert connection_options["auto_bind"] is True
    assert connection_options["raise_exceptions"] is True
    assert connection_options["receive_timeout"] == 10
    # No referral chasing: the container cannot reach those zones
    assert connection_options["auto_referrals"] is False
    assert connection_options["read_only"] is True

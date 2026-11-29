"""Offline tests for enrollment.py.

Run:  cd phase5 && python3 -m unittest -v test_enrollment
"""

import json
import unittest

import enrollment as en

OCC_ADD = ("Enter the account password: No password provided. The generated app password will "
           "therefore have limited capabilities.\napp password:\nAbCdEf123456\n")


def entry(matrix="@a:x.test", mailbox="a@x.test", **kw):
    return {"matrix_id": matrix, "nextcloud_uid": "uid-a", "mailbox": mailbox,
            "nc_app_password": "secret-nc", "imap_password": "secret-imap",
            "imap_token_id": 3, "nc_token_id": 9, **kw}


class OccOutput(unittest.TestCase):
    def test_the_password_is_the_line_after_the_label(self):
        self.assertEqual(en.parse_occ_app_password(OCC_ADD), "AbCdEf123456")

    def test_output_without_a_password_is_an_error_not_an_empty_string(self):
        with self.assertRaises(ValueError):
            en.parse_occ_app_password("The user does not exist\n")
        with self.assertRaises(ValueError):
            en.parse_occ_app_password("app password:\n")

    def test_the_newest_token_with_that_name_is_found(self):
        listing = "notice\n" + json.dumps([{"id": 4, "name": "MyOwn IA"}, {"id": 8, "name": "autre"}, {"id": 11, "name": "MyOwn IA"}])
        self.assertEqual(en.find_occ_token_id(listing, "MyOwn IA"), 11)

    def test_a_missing_token_name_is_an_error(self):
        with self.assertRaises(ValueError):
            en.find_occ_token_id(json.dumps([{"id": 1, "name": "x"}]), "MyOwn IA")


class UserList(unittest.TestCase):
    def test_a_missing_secret_means_nobody_is_enrolled(self):
        self.assertEqual(en.load_users(None), [])
        self.assertEqual(en.load_users({}), [])

    def test_enrolling_twice_replaces_instead_of_duplicating(self):
        users = en.upsert_user([entry()], entry(imap_token_id=99))
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]["imap_token_id"], 99)

    def test_another_person_is_added_next_to_the_first(self):
        users = en.upsert_user([entry()], entry("@b:x.test", "b@x.test"))
        self.assertEqual([u["matrix_id"] for u in users], ["@a:x.test", "@b:x.test"])

    def test_removal_returns_what_was_removed_so_its_tokens_can_be_revoked(self):
        users, removed = en.remove_user([entry(), entry("@b:x.test", "b@x.test")], "@a:x.test")
        self.assertEqual([u["matrix_id"] for u in users], ["@b:x.test"])
        self.assertEqual(removed["imap_token_id"], 3)

    def test_removing_someone_not_enrolled_changes_nothing(self):
        users, removed = en.remove_user([entry()], "@nobody:x.test")
        self.assertEqual(len(users), 1)
        self.assertIsNone(removed)

    def test_lookup_ignores_case_and_accepts_mailbox_or_matrix_id(self):
        users = [entry()]
        self.assertIsNotNone(en.find_enrolled(users, "A@X.test"))
        self.assertIsNotNone(en.find_enrolled(users, "@A:x.test"))
        self.assertIsNone(en.find_enrolled(users, "c@x.test"))

    def test_directory_lookup_accepts_the_account_email_or_the_mailbox(self):
        directory = [{"email": "A@x.test", "mailu_mailbox": None}, {"email": None, "mailu_mailbox": "b@x.test"}]
        self.assertIs(en.find_in_directory(directory, "a@x.test"), directory[0])
        self.assertIs(en.find_in_directory(directory, "B@x.test"), directory[1])


class NothingSecretIsShown(unittest.TestCase):
    def test_the_public_view_carries_no_credential(self):
        shown = json.dumps(en.public_view([entry()]))
        for secret in ("secret-nc", "secret-imap"):
            self.assertNotIn(secret, shown)
        self.assertIn("@a:x.test", shown)
        self.assertEqual(set(en.public_view([entry()])[0]), set(en.PUBLIC_KEYS))


if __name__ == "__main__":
    unittest.main()

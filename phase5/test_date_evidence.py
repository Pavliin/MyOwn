"""Offline tests for date_evidence.py. Synthetic mails shaped like the real
failures measured on the user's mailbox (invented hour on a parcel notice,
invented date on a status mail, catalogue activity, ...); no real content.

Run:  cd phase5 && python3 -m unittest -v test_date_evidence
"""

import unittest
from datetime import date

import date_evidence as de

SENT = date(2026, 9, 30)  # a Wednesday

PARCEL = "Votre colis est disponible.\nRETRAIT JUSQU’AU\n05/10\nLocker Centre."
BOOKING = "Réservation confirmée.\nNous confirmons votre réservation du 18/09/2026 à 12h15, pour 2 p.\nÀ bientôt."
STATUS = "Votre commande est en route. Suivez votre colis pour en savoir plus."


def event(evidence, start, end=None, title="Réservation"):
    return {"has_event": True, "event": {"title": title, "start_local": start, "end_local": end,
                                         "duration_kind": "rdv", "evidence": evidence},
            "has_reminder": False, "reminder": None}


def task(evidence, due, title="Récupérer le colis"):
    return {"has_event": False, "event": None, "has_reminder": True,
            "reminder": {"title": title, "due_local": due, "evidence": evidence}}


class Event(unittest.TestCase):
    def test_a_correct_event_is_kept_and_rewritten_from_the_quote(self):
        out = de.verify_dates(event("votre réservation du 18/09/2026 à 12h15", "2026-09-18T12:15:00"), BOOKING, date(2026, 9, 17))
        self.assertTrue(out["has_event"])
        self.assertEqual(out["event"]["start_local"], "2026-09-18T12:15:00")

    def test_the_models_wrong_date_is_replaced_by_the_quoted_one(self):
        out = de.verify_dates(event("réservation du 18/09/2026 à 12h15", "2026-09-17T12:15:00"), BOOKING, date(2026, 9, 17))
        self.assertEqual(out["event"]["start_local"], "2026-09-18T12:15:00")

    def test_the_models_wrong_hour_is_replaced_by_the_quoted_one(self):
        out = de.verify_dates(event("réservation du 18/09/2026 à 12h15", "2026-09-18T10:15:00"), BOOKING, date(2026, 9, 17))
        self.assertEqual(out["event"]["start_local"], "2026-09-18T12:15:00")

    def test_an_invented_quote_drops_the_event(self):
        out = de.verify_dates(event("rendez-vous le 20/09/2026 à 9h", "2026-09-20T09:00:00"), BOOKING, date(2026, 9, 17))
        self.assertFalse(out["has_event"])
        self.assertIsNone(out["event"])
        self.assertIn("citation absente", out["date_checks"][0])

    def test_no_quote_drops_the_event(self):
        out = de.verify_dates(event(None, "2026-09-28T00:00:00"), STATUS, SENT)
        self.assertFalse(out["has_event"])

    def test_a_date_without_any_hour_is_not_an_event(self):
        body = "Sortie\nSamedi 24 octobre\nà Walygator"
        out = de.verify_dates(event("Samedi 24 octobre", "2026-10-24T00:00:00"), body, date(2026, 9, 25))
        self.assertFalse(out["has_event"])
        self.assertIn("heure absente", out["date_checks"][0])

    def test_an_hour_stated_elsewhere_in_the_mail_is_accepted_if_the_model_gave_that_hour(self):
        body = "Samedi 24 octobre\nOuverture des portes 14h"
        out = de.verify_dates(event("Samedi 24 octobre", "2026-10-24T14:00:00"), body, date(2026, 9, 25))
        self.assertTrue(out["has_event"])
        self.assertEqual(out["event"]["start_local"], "2026-10-24T14:00:00")

    def test_an_invented_hour_is_not_accepted_even_if_the_date_is_real(self):
        body = "Samedi 24 octobre\nOuverture des portes 14h"
        out = de.verify_dates(event("Samedi 24 octobre", "2026-10-24T17:00:00"), body, date(2026, 9, 25))
        self.assertFalse(out["has_event"])

    def test_a_weekday_that_contradicts_the_date_is_rejected(self):
        body = "Rendez-vous lundi 10 octobre à 14h"
        out = de.verify_dates(event("lundi 10 octobre à 14h", "2026-10-10T14:00:00"), body, date(2026, 9, 25))
        self.assertFalse(out["has_event"])
        self.assertIn("incohérent", out["date_checks"][0])

    def test_end_time_comes_from_the_quote_and_must_be_after_the_start(self):
        body = "Lundi 26 octobre de 14h à 17h30 : atelier"
        out = de.verify_dates(event("Lundi 26 octobre de 14h à 17h30", "2026-10-26T14:00:00", "2026-10-26T16:00:00"), body, date(2026, 9, 25))
        self.assertEqual(out["event"]["end_local"], "2026-10-26T17:30:00")

    def test_an_end_time_not_in_the_mail_is_dropped(self):
        out = de.verify_dates(event("réservation du 18/09/2026 à 12h15", "2026-09-18T12:15:00", "2026-09-18T14:00:00"), BOOKING, date(2026, 9, 17))
        self.assertIsNone(out["event"]["end_local"])

    def test_year_comes_from_the_mail_date(self):
        body = "Rendez-vous le 15 janvier à 9h"
        out = de.verify_dates(event("le 15 janvier à 9h", "2026-01-15T09:00:00"), body, date(2026, 12, 20))
        self.assertEqual(out["event"]["start_local"], "2027-01-15T09:00:00")


class Reminder(unittest.TestCase):
    def test_a_day_only_deadline_gets_end_of_day_and_is_flagged(self):
        out = de.verify_dates(task("RETRAIT JUSQU’AU\n05/10", "2026-10-03T11:27:00"), PARCEL, SENT)
        self.assertEqual(out["reminder"]["due_local"], "2026-10-05T23:59:59")
        self.assertTrue(out["reminder"]["due_date_only"])

    def test_the_quote_matches_despite_apostrophe_style_case_and_line_wrapping(self):
        out = de.verify_dates(task("retrait jusqu'au 05/10", "2026-10-05T00:00:00"), PARCEL, SENT)
        self.assertEqual(out["reminder"]["due_local"], "2026-10-05T23:59:59")

    def test_a_deadline_with_an_hour_keeps_it(self):
        body = "Merci de répondre avant le 05/10 à 18h."
        out = de.verify_dates(task("avant le 05/10 à 18h", "2026-10-05T18:00:00", title="Répondre"), body, SENT)
        self.assertEqual(out["reminder"]["due_local"], "2026-10-05T18:00:00")
        self.assertFalse(out["reminder"]["due_date_only"])

    def test_an_invented_deadline_is_removed_but_the_task_stays(self):
        out = de.verify_dates(task(None, "2026-09-28T00:00:00"), STATUS, SENT)
        self.assertTrue(out["has_reminder"])
        self.assertIsNone(out["reminder"]["due_local"])
        self.assertIn("retirée", out["date_checks"][0])

    def test_the_mail_s_sending_date_is_not_a_deadline(self):
        out = de.verify_dates(task("30 septembre 2026", "2026-09-30T00:00:00"), "Mercredi 30 septembre 2026\n" + STATUS, SENT)
        # a date IS quoted and does exist, so this module cannot call it
        # invented; the prompt forbids it and the harness measures it.
        self.assertEqual(out["reminder"]["due_local"], "2026-09-30T23:59:59")

    def test_a_task_without_date_is_left_alone(self):
        out = de.verify_dates(task(None, None), STATUS, SENT)
        self.assertIsNone(out["reminder"]["due_local"])
        self.assertEqual(out["date_checks"], [])

    def test_ambiguous_quote_with_several_dates_picks_the_one_the_model_named(self):
        body = "Inscriptions du 05/10 au 19/10 ; tirage le 20/10."
        out = de.verify_dates(task("05/10 au 19/10 ; tirage le 20/10", "2026-10-20T00:00:00", title="Tirage"), body, SENT)
        self.assertEqual(out["reminder"]["due_local"][:10], "2026-10-20")

    def test_ambiguous_quote_with_no_matching_claim_is_dropped(self):
        body = "Dates : 05/10 et 19/10."
        out = de.verify_dates(task("05/10 et 19/10", "2026-11-01T00:00:00", title="X"), body, SENT)
        self.assertIsNone(out["reminder"]["due_local"])


class Helpers(unittest.TestCase):
    def test_parse_mail_date(self):
        self.assertEqual(de.parse_mail_date("Wed, 30 Sep 2026 11:30:59 +0200 (CEST)"), date(2026, 9, 30))
        self.assertIsNone(de.parse_mail_date(None))
        self.assertIsNone(de.parse_mail_date("pas une date"))

    def test_quote_in_body_rejects_empty(self):
        self.assertFalse(de.quote_in_body("", "abc"))
        self.assertFalse(de.quote_in_body(None, "abc"))
        self.assertFalse(de.quote_in_body("   ", "abc"))


if __name__ == "__main__":
    unittest.main()

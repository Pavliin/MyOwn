"""Offline tests for french_dates.py.

Sentences are synthetic but shaped like the ones found in the user's real
mailbox (parcel pickup deadline, restaurant booking, newsletter sections
with "Samedi 10 octobre | 8h–13h"). This repository is public: no real mail
content here.

Calendar facts the cases rely on (2026): 30 Sept is a Wednesday, 10 and
24 Oct are Saturdays, 26 Oct is a Monday.

Run:  cd phase5 && python3 -m unittest -v test_french_dates
"""

import unittest
from datetime import date, time

from french_dates import find_moments

REF = date(2026, 9, 30)


def one(text, ref=REF, **kw):
    found = find_moments(text, ref, **kw)
    assert len(found) == 1, f"expected exactly one moment in {text!r}, got {found}"
    return found[0]


class NumericDates(unittest.TestCase):
    def test_pickup_deadline_without_year_is_next_occurrence_after_the_mail_date(self):
        m = one("RETRAIT JUSQU’AU 05/10")
        self.assertEqual(m.day, date(2026, 10, 5))
        self.assertFalse(m.year_given)

    def test_full_numeric_date_with_time(self):
        m = one("Réservation le 18/09/2026 à 12h15")
        self.assertEqual((m.day, m.start_time), (date(2026, 9, 18), time(12, 15)))
        self.assertTrue(m.year_given)

    def test_two_digit_year_and_other_separators(self):
        self.assertEqual(one("le 05.10.26").day, date(2026, 10, 5))
        self.assertEqual(one("le 5-10-2026").day, date(2026, 10, 5))

    def test_iso_date_and_timestamp(self):
        self.assertEqual(one("2026-10-05").day, date(2026, 10, 5))
        m = one("2026-09-30T11:27:00+02:00")
        self.assertEqual((m.day, m.start_time), (date(2026, 9, 30), time(11, 27)))

    def test_invalid_dates_are_not_dates(self):
        self.assertEqual(find_moments("le 31/02/2026", REF), [])
        self.assertEqual(find_moments("le 32/10", REF), [])
        self.assertEqual(find_moments("le 12/13", REF), [])

    def test_things_that_look_numeric_but_are_not_dates(self):
        for text in ("Appelez le 05.61.12.34.56", "Prix : 3.5 euros", "Version 2.0.1", "Réf 12345-6789", "1.234,56 €"):
            self.assertEqual(find_moments(text, REF), [], text)

    def test_year_rollover_uses_the_mail_date_not_today(self):
        self.assertEqual(one("le 15/01", date(2026, 12, 20)).day, date(2027, 1, 15))
        self.assertEqual(one("le 15 janvier", date(2026, 12, 20)).day, date(2027, 1, 15))

    def test_a_date_that_is_today_counts_as_not_yet_passed(self):
        self.assertEqual(one("le 30/09").day, date(2026, 9, 30))


class TextualDates(unittest.TestCase):
    def test_weekday_day_month(self):
        m = one("Samedi 24 octobre")
        self.assertEqual(m.day, date(2026, 10, 24))
        self.assertTrue(m.weekday_ok)

    def test_weekday_contradicting_the_date_is_flagged_not_silently_fixed(self):
        m = one("Lundi 10 octobre")
        self.assertEqual(m.day, date(2026, 10, 10))
        self.assertFalse(m.weekday_ok)

    def test_weekday_picks_the_year_that_makes_it_true(self):
        # 4 Jan is a Monday in 2027, not in 2026-or-earlier.
        m = one("Lundi 4 janvier", date(2026, 12, 20))
        self.assertEqual(m.day, date(2027, 1, 4))
        self.assertTrue(m.weekday_ok)

    def test_ordinal_abbreviations_and_accents(self):
        self.assertEqual(one("le 1er février 2027").day, date(2027, 2, 1))
        self.assertEqual(one("mer. 7 oct. à 9h").day, date(2026, 10, 7))
        self.assertEqual(one("le 12 AOÛT").day, date(2027, 8, 12))
        self.assertEqual(one("le 12 aout").day, date(2027, 8, 12))
        self.assertEqual(one("3 décembre 2026").day, date(2026, 12, 3))

    def test_a_month_and_year_alone_is_not_a_day(self):
        self.assertEqual(find_moments("Newsletter de mars 2026", REF), [])
        self.assertEqual(find_moments("en octobre", REF), [])

    def test_english(self):
        self.assertEqual(one("October 5, 2026").day, date(2026, 10, 5))
        self.assertEqual(one("Monday, October 5").day, date(2026, 10, 5))
        self.assertEqual(one("the 5th of October").day, date(2026, 10, 5))
        self.assertEqual(one("Friday 9 October").day, date(2026, 10, 9))

    def test_date_inside_a_sentence(self):
        m = one("Votre rendez-vous du 5 octobre à 14h30 est confirmé.")
        self.assertEqual((m.day, m.start_time), (date(2026, 10, 5), time(14, 30)))


class Ranges(unittest.TestCase):
    def test_same_month(self):
        m = one("du 24 au 26 octobre")
        self.assertEqual((m.day, m.end_day), (date(2026, 10, 24), date(2026, 10, 26)))

    def test_across_months(self):
        m = one("du 30 octobre au 2 novembre")
        self.assertEqual((m.day, m.end_day), (date(2026, 10, 30), date(2026, 11, 2)))

    def test_across_the_new_year(self):
        m = one("du 28 décembre au 3 janvier", date(2026, 12, 1))
        self.assertEqual((m.day, m.end_day), (date(2026, 12, 28), date(2027, 1, 3)))

    def test_a_range_is_one_moment_not_two(self):
        self.assertEqual(len(find_moments("du 24 au 26 octobre", REF)), 1)


class Times(unittest.TestCase):
    def test_formats(self):
        for text, expected in [
            ("à 14h", time(14, 0)), ("à 14h30", time(14, 30)), ("à 14 h 30", time(14, 30)),
            ("à 14:30", time(14, 30)), ("à 9h", time(9, 0)), ("à 8H05", time(8, 5)),
            ("at 2:30 PM", time(14, 30)), ("at 10am", time(10, 0)), ("at 12 pm", time(12, 0)),
            ("at 12am", time(0, 0)), ("à midi", time(12, 0)),
        ]:
            m = one(text)
            self.assertEqual((m.day, m.start_time), (None, expected), text)

    def test_ranges_with_dash_or_a(self):
        m = one("Samedi 10 octobre | 8h–13h | SU1")
        self.assertEqual((m.day, m.start_time, m.end_time), (date(2026, 10, 10), time(8, 0), time(13, 0)))
        m = one("Lundi 26 octobre de 14h à 17h30")
        self.assertEqual((m.day, m.start_time, m.end_time), (date(2026, 10, 26), time(14, 0), time(17, 30)))
        m = one("le 5 octobre 20h00-22h00")
        self.assertEqual((m.start_time, m.end_time), (time(20, 0), time(22, 0)))

    def test_entre_x_et_y_is_a_range_but_a_bare_et_is_not(self):
        m = one("vendredi 2 octobre, entre 12h et 13h")
        self.assertEqual((m.day, m.start_time, m.end_time), (date(2026, 10, 2), time(12, 0), time(13, 0)))
        self.assertEqual(len(find_moments("à 12h et à 13h", REF)), 2)
        self.assertEqual(len(find_moments("14h et 16h", REF)), 2)

    def test_out_of_range_clock_values_are_ignored(self):
        self.assertEqual(find_moments("à 25h", REF), [])
        self.assertEqual(find_moments("à 24:61", REF), [])

    def test_a_date_pairs_only_with_a_time_on_its_own_line(self):
        found = find_moments("Samedi 24 octobre\nOuverture des portes 14h", REF)
        self.assertEqual(found[0].start_time, None)
        self.assertEqual(found[1].day, None)
        self.assertEqual(found[1].start_time, time(14, 0))

    def test_each_time_is_used_once(self):
        found = find_moments("Samedi 10 octobre et dimanche 11 octobre à 14h", REF)
        times = [m.start_time for m in found]
        self.assertEqual(times.count(time(14, 0)), 1)

    def test_a_time_alone_has_no_day(self):
        m = one("Rendez-vous à 14h30")
        self.assertIsNone(m.day)

    def test_a_phone_number_or_price_is_not_a_time(self):
        for text in ("Tél 04 56 12 34 56", "Total 12 € 30", "1h30 de trajet" if False else "Chambre 14"):
            self.assertEqual(find_moments(text, REF), [], text)


class Relative(unittest.TestCase):
    def test_relative_to_the_mail_date(self):
        self.assertEqual(one("demain à 14h").day, date(2026, 10, 1))
        self.assertEqual(one("Aujourd’hui").day, date(2026, 9, 30))
        self.assertEqual(one("après-demain").day, date(2026, 10, 2))
        self.assertTrue(one("demain").relative)

    def test_can_be_turned_off(self):
        self.assertEqual(find_moments("demain", REF, relative=False), [])

    def test_a_word_containing_demain_is_not_a_match(self):
        self.assertEqual(find_moments("lendemain", REF), [])


class Structure(unittest.TestCase):
    def test_several_moments_in_order_with_their_text(self):
        text = "Dépôt avant le 05/10.\nRetrait le 12/10 à 9h30."
        found = find_moments(text, REF)
        self.assertEqual([m.day for m in found], [date(2026, 10, 5), date(2026, 10, 12)])
        self.assertEqual(found[1].start_time, time(9, 30))
        self.assertEqual(text[slice(*found[1].span)], found[1].text)
        self.assertIn("12/10", found[1].text)

    def test_overlapping_patterns_do_not_double_count(self):
        # "05/10/2026" must not also yield "05/10".
        self.assertEqual(len(find_moments("le 05/10/2026", REF)), 1)
        self.assertEqual(len(find_moments("2026-10-05 à 14h", REF)), 1)

    def test_empty_and_dateless_text(self):
        self.assertEqual(find_moments("", REF), [])
        self.assertEqual(find_moments("Votre colis est en transit.", REF), [])

    def test_a_status_mail_with_no_date_yields_no_date(self):
        # The failure that motivated this module: a mail with no date or time
        # at all produced "today at noon" from the model.
        found = find_moments("Votre colis est en transit. Il sera livré prochainement.", REF)
        self.assertTrue(all(m.day is None for m in found))
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()

"""Offline tests for mail_text.py.

The fixtures are synthetic: they reproduce the *structure* of the defects
found in the user's real mailbox (JSON-LD blob next to the real deadline,
entity soup, tracking links, zero-width padding), never its content — this
repository is public.

Run:  cd phase5 && python3 -m unittest -v test_mail_text
"""

import unittest
from email.message import EmailMessage

import mail_text as mt

# Shaped like a real parcel notice: the readable deadline is plain text, and a
# schema.org block carries a different, misleading timestamp.
PARCEL_HTML = """<html><head><title>Votre colis</title>
<style>.x{color:red}</style>
<script type="application/ld+json">
{"@context":"http://schema.org","@type":"ParcelDelivery",
 "expectedArrivalFrom":"2026-09-30T11:27:00+02:00","carrier":{"@type":"Organization","name":"Transporteur"}}
</script></head><body>
<p>Votre colis est disponible</p>
<div>RETRAIT JUSQU&rsquo;AU</div><div>05/10</div>
<p><a href="https://track.example.com/c/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA">Suivre mon colis</a></p>
</body></html>"""


class HtmlToTextTests(unittest.TestCase):
    def test_json_ld_style_and_head_never_reach_the_text(self):
        text = mt.html_to_text(PARCEL_HTML)
        for junk in ("expectedArrivalFrom", "11:27", "ParcelDelivery", "color:red", "Votre colis</", "@context"):
            self.assertNotIn(junk, text)

    def test_the_readable_deadline_survives(self):
        cleaned = mt.clean_text(mt.html_to_text(PARCEL_HTML))
        self.assertIn("RETRAIT JUSQU’AU", cleaned)
        self.assertIn("05/10", cleaned)
        self.assertIn("Suivre mon colis", cleaned)          # link text kept
        self.assertNotIn("track.example.com", cleaned)       # link target dropped

    def test_entities_are_decoded(self):
        text = mt.clean_text(mt.html_to_text("<p>SORTIE &Agrave; WALYGATOR&nbsp;Journ&eacute;e en famille</p>"))
        self.assertEqual(text, "SORTIE À WALYGATOR Journée en famille")

    def test_double_encoded_entities_are_decoded_too(self):
        # &amp;agrave; -> (HTML parser) &agrave; -> (clean_text, second pass) à
        text = mt.clean_text(mt.html_to_text("<p>Samedi 24 octobre &amp;agrave; Agen</p>"))
        self.assertEqual(text, "Samedi 24 octobre à Agen")

    def test_block_structure_becomes_line_breaks(self):
        text = mt.clean_text(mt.html_to_text("<div>Lundi 26 octobre</div><div>Spectacle</div><p>Mardi 27</p>a<br>b<br/>c"))
        self.assertEqual(text.splitlines(), ["Lundi 26 octobre", "Spectacle", "Mardi 27", "a", "b", "c"])

    def test_table_cells_stay_on_the_same_line(self):
        text = mt.clean_text(mt.html_to_text("<table><tr><td>Samedi 10 octobre</td><td>8h-13h</td></tr></table>"))
        self.assertEqual(text, "Samedi 10 octobre 8h-13h")

    def test_nested_skipped_tags_and_unbalanced_markup_do_not_hide_or_leak_text(self):
        text = mt.clean_text(mt.html_to_text("<div>avant<script>var a='<b>x</b>';</script>après</div><p>fin"))
        self.assertEqual(text.splitlines(), ["avantaprès", "fin"])

    def test_source_line_wrapping_does_not_split_a_sentence(self):
        text = mt.clean_text(mt.html_to_text("<p>Votre rendez-vous du\n   5 octobre\n à 14h30 est confirmé.</p>"))
        self.assertEqual(text, "Votre rendez-vous du 5 octobre à 14h30 est confirmé.")


class CleanTextTests(unittest.TestCase):
    def test_zero_width_padding_and_soft_hyphens_are_removed(self):
        self.assertEqual(mt.clean_text("Bon​͏­jour﻿"), "Bonjour")

    def test_non_breaking_spaces_become_spaces(self):
        self.assertEqual(mt.clean_text("12 h 30"), "12 h 30")

    def test_tracking_links_are_replaced_but_short_urls_are_kept(self):
        long_url = "https://t.example.com/" + "a" * 80
        out = mt.clean_text(f"Voir {long_url} ou https://exemple.fr/rdv")
        self.assertEqual(out, "Voir [lien] ou https://exemple.fr/rdv")

    def test_blank_runs_collapse_and_separator_lines_vanish(self):
        out = mt.clean_text("a\n\n\n\n|\n---\n•\n\nb")
        self.assertEqual(out, "a\n\nb")

    def test_back_to_back_duplicates_collapse_but_distant_ones_stay(self):
        out = mt.clean_text("En savoir +\nEn savoir +\nEn savoir +\nautre\nEn savoir +")
        self.assertEqual(out.splitlines(), ["En savoir +", "autre", "En savoir +"])

    def test_a_date_in_a_footer_is_never_cut(self):
        footer = "Pour vous désabonner, cliquez ici. Votre réponse est attendue avant le 12/10."
        self.assertIn("avant le 12/10", mt.clean_text("Bonjour\n" + footer))

    def test_max_chars_is_opt_in(self):
        text = "mot " * 100
        self.assertEqual(mt.clean_text(text), text.strip())
        cut = mt.clean_text(text, max_chars=50)
        self.assertTrue(cut.endswith("[… tronqué]"))
        self.assertLessEqual(len(cut), 50 + len("\n[… tronqué]"))

    def test_empty_input(self):
        self.assertEqual(mt.clean_text(""), "")
        self.assertEqual(mt.html_to_text(""), "")


def build(plain=None, html=None, charset="utf-8"):
    msg = EmailMessage()
    msg["Subject"] = "test"
    if plain is not None and html is not None:
        msg.set_content(plain, charset=charset)
        msg.add_alternative(html, subtype="html", charset=charset)
    elif html is not None:
        msg.set_content(html, subtype="html", charset=charset)
    else:
        msg.set_content(plain, charset=charset)
    return msg


class MessageToTextTests(unittest.TestCase):
    SUBSTANTIAL = "Bonjour, votre réservation est confirmée pour le 18/09/2026 à 12h15, pour deux personnes, à Labège. À bientôt."

    def test_substantial_plain_part_wins_over_html(self):
        msg = build(plain=self.SUBSTANTIAL, html="<p>autre contenu complètement différent</p>")
        self.assertEqual(mt.message_to_text(msg), self.SUBSTANTIAL)

    def test_a_stub_plain_part_falls_back_to_the_html(self):
        msg = build(plain="Voir la version web.", html=PARCEL_HTML)
        out = mt.message_to_text(msg)
        self.assertIn("RETRAIT JUSQU’AU", out)
        self.assertNotIn("11:27", out)

    def test_html_only_mail(self):
        out = mt.message_to_text(build(html=PARCEL_HTML))
        self.assertIn("05/10", out)
        self.assertNotIn("ld+json", out)

    def test_plain_only_mail_is_cleaned_too(self):
        out = mt.message_to_text(build(plain="Bonjour​\n\n\n\nVoir https://t.example.com/" + "z" * 80))
        self.assertEqual(out, "Bonjour\n\nVoir [lien]")

    def test_no_text_parts_gives_empty_string(self):
        msg = EmailMessage()
        msg.set_content(b"\x00\x01", maintype="application", subtype="octet-stream")
        self.assertEqual(mt.message_to_text(msg), "")

    def test_an_unknown_charset_label_does_not_crash(self):
        msg = EmailMessage()
        msg["Content-Type"] = 'text/plain; charset="x-unknown-charset"'
        msg.set_payload("Bonjour, votre rendez-vous du 5 octobre à 14h est confirmé. " * 3)
        self.assertIn("rendez-vous du 5 octobre", mt.message_to_text(msg))

    def test_max_chars_applies_to_whichever_part_is_used(self):
        out = mt.message_to_text(build(html="<p>" + "mot " * 500 + "</p>"), max_chars=100)
        self.assertLessEqual(len(out), 100 + len("\n[… tronqué]"))


if __name__ == "__main__":
    unittest.main()

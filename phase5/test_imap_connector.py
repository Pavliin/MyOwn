"""Offline tests for how imap_connector checks the server certificate.

Run:  cd phase5 && python3 -m unittest -v test_imap_connector
"""

import os
import ssl
import unittest
from unittest import mock

os.environ.setdefault("MYOWN_DOMAIN", "example.test")

import imap_connector


class FakeContext:
    """Records what the connection asks the TLS layer to verify."""

    def __init__(self):
        self.server_hostname = None

    def wrap_socket(self, sock, server_hostname=None):
        self.server_hostname = server_hostname
        raise OSError("stop after the TLS wrap, nothing to talk to")


def connect(tls_name):
    ctx = FakeContext()
    with mock.patch.object(imap_connector, "IMAP_TLS_NAME", tls_name), \
         mock.patch("imaplib.IMAP4._create_socket", return_value=object()):
        with unittest.TestCase().assertRaises(OSError):
            imap_connector._ImapSSL("mailu-front.mailu.svc.cluster.local", 993, ssl_context=ctx)
    return ctx.server_hostname


class TlsServerName(unittest.TestCase):
    def test_the_certificate_is_checked_for_the_public_name_when_one_is_set(self):
        self.assertEqual(connect("mailu.example.test"), "mailu.example.test")

    def test_without_a_name_the_connection_address_is_checked_as_before(self):
        self.assertEqual(connect(None), "mailu-front.mailu.svc.cluster.local")


class CertificateIsReallyVerified(unittest.TestCase):
    """imaplib.IMAP4_SSL without a context verifies nothing at all."""

    def test_the_default_context_checks_the_chain_and_the_host_name(self):
        seen = {}

        def capture(self_ctx, sock, server_hostname=None):
            seen.update(verify_mode=self_ctx.verify_mode, check_hostname=self_ctx.check_hostname, name=server_hostname)
            raise OSError("stop after the TLS wrap")

        with mock.patch("imaplib.IMAP4._create_socket", return_value=object()), \
             mock.patch.object(ssl.SSLContext, "wrap_socket", capture), \
             mock.patch.object(imap_connector, "IMAP_TLS_NAME", None):
            with self.assertRaises(OSError):
                imap_connector._ImapSSL("mail.example.test", 993)
        self.assertEqual(seen["verify_mode"], ssl.CERT_REQUIRED)
        self.assertTrue(seen["check_hostname"])
        self.assertEqual(seen["name"], "mail.example.test")


if __name__ == "__main__":
    unittest.main()

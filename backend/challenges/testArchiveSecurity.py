from io import BytesIO
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from challenges.adapters.archives import extract_challenge_archive
from challenges.domain.challengePackage import ChallengePackageError


def make_archive(entries):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, content in entries:
            archive.writestr(name, content)
    return SimpleUploadedFile(
        "challenge.zip", buffer.getvalue(), content_type="application/zip"
    )


class ArchiveSecurityTests(SimpleTestCase):
    def assert_rejected(self, upload, message):
        with TemporaryDirectory() as root:
            with self.assertRaisesMessage(ChallengePackageError, message):
                extract_challenge_archive(upload, root)

    def test_rejects_an_empty_archive(self):
        self.assert_rejected(make_archive([]), "The ZIP is empty.")

    def test_rejects_encrypted_entries(self):
        upload = make_archive([("greeting/greeting.json", "{}")])
        data = bytearray(upload.read())
        for signature, offset in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
            index = data.index(signature)
            flags = int.from_bytes(data[index + offset : index + offset + 2], "little")
            data[index + offset : index + offset + 2] = (flags | 1).to_bytes(
                2, "little"
            )
        encrypted = SimpleUploadedFile(
            "challenge.zip", bytes(data), content_type="application/zip"
        )

        self.assert_rejected(encrypted, "encrypted file")

    def test_rejects_casefold_duplicate_entries(self):
        upload = make_archive(
            [("greeting/a.txt", "first"), ("greeting/A.TXT", "second")]
        )

        self.assert_rejected(upload, "duplicate file")

    def test_rejects_a_top_level_file(self):
        upload = make_archive(
            [("greeting/greeting.json", "{}"), ("README.txt", "not a package")]
        )

        self.assert_rejected(upload, "exactly one top-level challenge folder")

    def test_rejects_reserved_filenames(self):
        upload = make_archive([("greeting/CON.txt", "reserved")])

        self.assert_rejected(upload, "reserved filename")

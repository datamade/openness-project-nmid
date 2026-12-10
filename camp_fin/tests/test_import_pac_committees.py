import csv
import tempfile

from django.core.management import call_command
from django.test import TransactionTestCase

from camp_fin.models import PAC, Entity, EntityType

FIELDNAMES = ["CommitteeName", "CommitteeType", "StateID", "IdNumber"]


def write_pac_csv(rows):
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
    writer.writeheader()
    writer.writerows(rows)
    f.close()
    return f.name


def row(name, state_id=""):
    return {
        "CommitteeName": name,
        "CommitteeType": "PAC",
        "StateID": state_id,
        "IdNumber": "x",
    }


class ImportPacCommitteesTestCase(TransactionTestCase):
    def test_reimport_links_by_name_without_state_id(self):
        path = write_pac_csv([row("Friends of New Mexico")])

        call_command("import_pac_committees", file=path)
        call_command("import_pac_committees", file=path)

        self.assertEqual(PAC.objects.filter(name="Friends of New Mexico").count(), 1)

    def test_name_collision_does_not_raise(self):
        path = write_pac_csv([row("Friends of New Mexico")])
        call_command("import_pac_committees", file=path)

        entity_type = EntityType.objects.get(description="PAC")
        PAC.objects.create(
            name="Friends of New Mexico",
            slug="friends-of-new-mexico-dupe",
            entity=Entity.objects.create(entity_type=entity_type),
        )

        with self.assertLogs(
            "camp_fin.management.commands.import_pac_committees", level="WARNING"
        ):
            call_command("import_pac_committees", file=path)

        self.assertEqual(PAC.objects.filter(name="Friends of New Mexico").count(), 2)

    def test_pac_with_state_id_links_by_state_id(self):
        path = write_pac_csv([row("State Linked PAC", "1234")])

        call_command("import_pac_committees", file=path)
        call_command("import_pac_committees", file=path)

        self.assertEqual(PAC.objects.filter(entity__user_id=1234).count(), 1)

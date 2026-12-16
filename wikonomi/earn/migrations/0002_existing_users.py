from django.conf import settings
from django.db import migrations


def assign_ids(apps, schema_editor):
    db = schema_editor.connection.alias
    members = apps.get_model("earn", "Contributor").objects.using(db)
    users = apps.get_model(settings.AUTH_USER_MODEL).objects.using(db)
    for pk in users.values_list("pk", flat=True).iterator():
        members.get_or_create(user_id=pk)


class Migration(migrations.Migration):
    dependencies = [("earn", "0001_initial")]
    operations = [migrations.RunPython(assign_ids, migrations.RunPython.noop)]

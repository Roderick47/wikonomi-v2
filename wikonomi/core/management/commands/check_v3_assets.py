import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Ensure collectstatic copied every V3 chunk and compressed variant."

    def handle(self, **options):
        source = Path(settings.BASE_DIR) / "core/static/v3"
        output = Path(settings.STATIC_ROOT) / "v3"
        manifest = json.loads((source / "manifest.json").read_text())
        if "src/shell.tsx" not in manifest:
            raise CommandError("No V3 shell entry")
        for name in ("server.css", "leaflet/leaflet.js", "leaflet/leaflet.css", "leaflet/images/marker-icon.png"):
            if not (output / name).is_file():
                raise CommandError(f"Missing server page asset: {name}")
        for entry in manifest.values():
            for name in [entry["file"], *entry.get("css", []), *entry.get("assets", [])]:
                for suffix in (("", ".br", ".gz") if name.endswith((".css", ".js")) else ("",)):
                    path = output / (name + suffix)
                    if not path.is_file() or not path.stat().st_size:
                        raise CommandError(f"Missing V3 asset: {path.name}")
        self.stdout.write("V3 assets ready")

#!/usr/bin/env python3
"""
Génère un repo.json pour Feather/AltStore en suivant la dernière
release du dépôt surrel14/RedditFilter.
"""

import json
import os
import re
import sys
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError

# --- Configuration ---
UPSTREAM_REPO = "surrel14/RedditFilter"
OUTPUT_FILE = "repo.json"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")  # Optionnel mais recommandé

# Identifiants de votre "source"
SOURCE_NAME = "RedditFilter Repo"
SOURCE_IDENTIFIER = "com.surrel14.redditfilter.repo"
SOURCE_SUBTITLE = "Builds de Reddit Deluxe avec filtrage"
SOURCE_DESCRIPTION = "Dépôt pour Reddit Deluxe, un client Reddit modifié avec fonction de filtrage du contenu."
SOURCE_ICON_URL = "https://github.com/surrel14/RedditFilter/raw/main/icon.png" # À vérifier
SOURCE_WEBSITE = "https://github.com/surrel14/RedditFilter"
SOURCE_TINT_COLOR = "#FF4500"

# Identifiants de l'app
APP_NAME = "Reddit Deluxe"
APP_BUNDLE_ID = "com.reddit.Reddit"
APP_DEVELOPER = "surrel14"
APP_SUBTITLE = "Filtrage du contenu Reddit"
APP_CATEGORY = "social"
APP_LOCALIZED_DESCRIPTION = "Client Reddit modifié avec options de filtrage avancées."
APP_ICON_URL = "https://github.com/surrel14/RedditFilter/raw/main/icon.png" # À vérifier
APP_TINT_COLOR = "#FF4500"


def fetch_latest_release():
    """Récupère la dernière release stable depuis l'API GitHub."""
    url = f"https://api.github.com/repos/{UPSTREAM_REPO}/releases/latest"
    headers = {"Accept": "application/vnd.github.v3+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    req = Request(url, headers=headers)
    try:
        with urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as e:
        print(f"Erreur API GitHub : {e.code} - {e.reason}", file=sys.stderr)
        return None


def extract_ipa_asset(release):
    """Trouve l'asset .ipa dans la release et retourne ses infos."""
    if not release or not release.get("assets"):
        return None
    for asset in release["assets"]:
        if asset["name"].lower().endswith(".ipa"):
            return asset
    return None


def get_version_from_tag(tag_name):
    """Nettoie le tag (ex: 'v2026.40.0' -> '2026.40.0')."""
    if tag_name and tag_name.lower().startswith("v"):
        return tag_name[1:]
    return tag_name


def build_app_entry(release, asset):
    """Construit l'objet 'app' pour le JSON."""
    version = get_version_from_tag(release.get("tag_name", "0.0.0"))
    release_date = release.get("published_at") or datetime.now(timezone.utc).isoformat()
    release_notes = release.get("body") or f"Version {version}"

    return {
        "name": APP_NAME,
        "bundleIdentifier": APP_BUNDLE_ID,
        "developerName": APP_DEVELOPER,
        "subtitle": APP_SUBTITLE,
        "category": APP_CATEGORY,
        "version": version,
        "versionDate": release_date,
        "versionDescription": release_notes.strip(),
        "downloadURL": asset["browser_download_url"],
        "size": asset["size"],
        "localizedDescription": APP_LOCALIZED_DESCRIPTION,
        "iconURL": APP_ICON_URL,
        "tintColor": APP_TINT_COLOR,
        "screenshotURLs": [],
        "appPermissions": {
            "entitlements": [],
            "privacy": {}
        }
    }


def build_root_json(app_entry):
    """Construit l'objet racine du repo."""
    return {
        "name": SOURCE_NAME,
        "identifier": SOURCE_IDENTIFIER,
        "apiVersion": "v2",
        "subtitle": SOURCE_SUBTITLE,
        "description": SOURCE_DESCRIPTION,
        "iconURL": SOURCE_ICON_URL,
        "website": SOURCE_WEBSITE,
        "sourceURL": "",  # Sera rempli si on connaît l'URL hébergée, sinon vide.
        "apps": [app_entry]
    }


def main():
    print(f"🔍 Recherche de la dernière release de {UPSTREAM_REPO}...")
    release = fetch_latest_release()
    if not release:
        print("❌ Impossible de récupérer la release.", file=sys.stderr)
        sys.exit(1)

    asset = extract_ipa_asset(release)
    if not asset:
        print("❌ Aucun fichier .ipa trouvé dans la dernière release.", file=sys.stderr)
        sys.exit(1)

    print(f"✅ Release trouvée : {release['tag_name']}")
    print(f"   Asset : {asset['name']} ({asset['size']} octets)")

    app_entry = build_app_entry(release, asset)
    root_json = build_root_json(app_entry)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(root_json, f, indent=2, ensure_ascii=False)
    print(f"💾 Fichier '{OUTPUT_FILE}' généré avec succès.")


if __name__ == "__main__":
    main()

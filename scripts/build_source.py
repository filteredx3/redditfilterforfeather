#!/usr/bin/env python3
"""
Génère un repo.json pour Feather/AltStore en suivant la dernière
release du dépôt surrel14/RedditFilter.
"""

import json
import os
import sys
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError

# --- Configuration ---
UPSTREAM_REPO = "surrel14/RedditFilter"
OUTPUT_FILE = "repo.json"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
GITHUB_REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "")  # ex: "user/repo"

# Identifiants de votre "source"
SOURCE_NAME = "RedditFilter Repo"
SOURCE_IDENTIFIER = "com.surrel14.redditfilter.repo"
SOURCE_SUBTITLE = "Builds de Reddit Deluxe avec filtrage"
SOURCE_DESCRIPTION = "Dépôt pour Reddit Deluxe, un client Reddit modifié avec fonction de filtrage du contenu."
SOURCE_WEBSITE = "https://github.com/surrel14/RedditFilter"
SOURCE_TINT_COLOR = "#FF4500"

# Identifiants de l'app
APP_NAME = "Reddit Deluxe"
APP_BUNDLE_ID = "com.reddit.Reddit"
APP_DEVELOPER = "surrel14"
APP_SUBTITLE = "Filtrage du contenu Reddit"
APP_CATEGORY = "social"
APP_LOCALIZED_DESCRIPTION = "Client Reddit modifié avec options de filtrage avancées."
APP_TINT_COLOR = "#FF4500"

# ID de l'app Reddit sur l'App Store (pour récupérer l'icône officielle)
REDDIT_APP_STORE_ID = "1064216828"

# Fallback ultime (générique, toujours accessible)
FALLBACK_ICON_URL = "https://raw.githubusercontent.com/mrdrvt99/Altstore-Repository/main/icons/placeholder.png"


def fetch_latest_release():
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
    if not release or not release.get("assets"):
        return None
    for asset in release["assets"]:
        if asset["name"].lower().endswith(".ipa"):
            return asset
    return None


def get_version_from_tag(tag_name):
    if tag_name and tag_name.lower().startswith("v"):
        return tag_name[1:]
    return tag_name or "0.0.0"


def resolve_icon_url():
    """
    Détermine l'URL de l'icône selon cette priorité :
    1. icon.png dans le dépôt miroir (URL raw)
    2. icône officielle Reddit via l'API iTunes (512x512)
    3. fallback statique
    """
    # 1. Icône locale dans le dépôt miroir
    if GITHUB_REPOSITORY and os.path.exists("icon.png"):
        url = f"https://raw.githubusercontent.com/{GITHUB_REPOSITORY}/main/icon.png"
        print(f"🎨 Icône locale détectée : {url}")
        return url

    # 2. Icône officielle Reddit via iTunes
    print("🎨 Récupération de l'icône officielle Reddit depuis iTunes...")
    try:
        lookup_url = f"https://itunes.apple.com/lookup?id={REDDIT_APP_STORE_ID}&country=us"
        with urlopen(lookup_url, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("resultCount", 0) > 0:
            artwork = data["results"][0].get("artworkUrl512")
            if artwork:
                print(f"   → {artwork}")
                return artwork
    except Exception as e:
        print(f"⚠️  Échec iTunes : {e}", file=sys.stderr)

    # 3. Fallback
    print(f"⚠️  Utilisation du fallback : {FALLBACK_ICON_URL}")
    return FALLBACK_ICON_URL


def build_app_entry(release, asset, icon_url):
    version = get_version_from_tag(release.get("tag_name", "0.0.0"))
    release_date = release.get("published_at") or datetime.now(timezone.utc).isoformat()
    release_notes = (release.get("body") or f"Version {version}").strip()
    if not release_notes:
        release_notes = f"Version {version}"

    return {
        "name": APP_NAME,
        "bundleIdentifier": APP_BUNDLE_ID,
        "developerName": APP_DEVELOPER,
        "subtitle": APP_SUBTITLE,
        "category": APP_CATEGORY,
        "version": version,
        "versionDate": release_date,
        "versionDescription": release_notes,
        "downloadURL": asset["browser_download_url"],
        "size": asset["size"],
        "localizedDescription": APP_LOCALIZED_DESCRIPTION,
        "iconURL": icon_url,
        "tintColor": APP_TINT_COLOR,
        "screenshotURLs": [],
        "appPermissions": {
            "entitlements": [],
            "privacy": {}
        }
    }


def build_root_json(app_entry, icon_url):
    return {
        "name": SOURCE_NAME,
        "identifier": SOURCE_IDENTIFIER,
        "apiVersion": "v2",
        "subtitle": SOURCE_SUBTITLE,
        "description": SOURCE_DESCRIPTION,
        "iconURL": icon_url,
        "website": SOURCE_WEBSITE,
        "sourceURL": "",
        "apps": [app_entry]
    }


def main():
    print(f"🔍 Recherche de la dernière release de {UPSTREAM_REPO}...")
    release = fetch_latest_release()
    if not release:
        sys.exit("❌ Impossible de récupérer la release.")

    asset = extract_ipa_asset(release)
    if not asset:
        sys.exit("❌ Aucun fichier .ipa dans la dernière release.")

    print(f"✅ Release : {release['tag_name']}")
    print(f"   Asset   : {asset['name']} ({asset['size']} octets)")

    icon_url = resolve_icon_url()

    app_entry = build_app_entry(release, asset, icon_url)
    root_json = build_root_json(app_entry, icon_url)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(root_json, f, indent=2, ensure_ascii=False)
    print(f"💾 '{OUTPUT_FILE}' généré.")


if __name__ == "__main__":
    main()

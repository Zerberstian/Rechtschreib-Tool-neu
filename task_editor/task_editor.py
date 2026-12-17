import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# regex pattern used for finding the predecessor id for auto-id generation
import re
from datetime import datetime
from typing import Callable

import requests
from dtos import *
from program_logic.path import Path
from program_logic.version_check import CATALOGUE_REPO, VERIFY_SSL

# Publishing goes through the GitHub API, so the editor needs no Git installation
API_URL = f"https://api.github.com/repos/{CATALOGUE_REPO}/contents/Aufgabenkatalog.json"

def generate_auto_id(field_idx: int, subfield_idx: int, task_list: list[TaskDto]) -> str:
    # generating new ids based on the predecessor id
    field_num = field_idx + 1
    subfield_num = subfield_idx + 1

    # getting the highest id (predecessor) from the selection
    max_num = 0
    for task in task_list:
        if task.task_id:
            match = re.match(rf'^{field_num}\.{subfield_num}\.(\d+)$', task.task_id)
            if match:
                max_num = max(max_num, int(match.group(1)))

    return f"{field_num}.{subfield_num}.{max_num + 1}"

def find_task_by_id(catalogue: CatalogueDto, task_id: str) -> FoundTaskDto | None:
    for field_idx, field in enumerate(catalogue.fields):
        for subfield_idx, subfield in enumerate(field.subfields):
            for task_idx, task in enumerate(subfield.tasks):
                if task.task_id == task_id:
                    return FoundTaskDto(field_idx, subfield_idx, task_idx, task)
    return None

def count_tasks(catalogue: CatalogueDto) -> int:
    total = 0
    for field in catalogue.fields:
        for subfield in field.subfields:
            total += len(subfield.tasks)
    return total

EXAMPLE_CREDENTIALS = ConfigDto(
    username="dein_github_username",
    token="ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
)

def editor_dir() -> str:
    # Folder for credentials.json: beside the exe, or task_editor\ when running the source
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(__file__)

def credentials_path() -> str:
    return os.path.join(editor_dir(), 'credentials.json')

def credentials_notice() -> str:
    path = credentials_path()
    step_one = ("Diese Datei mit einem Texteditor öffnen" if os.path.exists(path)
                else "Diese Datei anlegen")
    return ("Zum Veröffentlichen werden GitHub-Zugangsdaten benötigt.\n\n"
            f"1. {step_one}:\n{path}\n\n"
            "2. Einen Token erstellen, der nur auf den Aufgabenkatalog schreiben darf:\n"
            "https://github.com/settings/personal-access-tokens/new?name=Aufgabeneditor"
            f"&target_name={CATALOGUE_REPO.split('/')[0]}&expires_in=366&contents=write\n"
            f'Dort unter "Repository access" "Only select repositories" und {CATALOGUE_REPO} wählen.\n\n'
            "3. GitHub-Benutzername und Token eintragen:\n"
            '{"username": "github_name", "token": "github_pat_..."}\n\n'
            "4. Die Datei speichern und hier erneut speichern.\n\n"
            "Die Datei nie weitergeben, sie erlaubt Schreibzugriff auf den Aufgabenkatalog.")

def load_credentials() -> ConfigDto:
    path = credentials_path()

    # The exe falls back to a credentials.json compiled into it (see README).
    # One beside the exe wins, so a new token works without a rebuild.
    bundled = os.path.join(os.path.dirname(__file__), 'credentials.json')
    if not os.path.exists(path) and os.path.exists(bundled):
        path = bundled

    if not os.path.exists(path):
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(EXAMPLE_CREDENTIALS.to_dict(), f, indent=2, ensure_ascii=False)
        except OSError as e:
            print(f"🔴 Beispiel-Datei konnte nicht erstellt werden: {e}")
            return ConfigDto(None, None)

        print(credentials_notice())
        return ConfigDto(None, None) # no commit possible if no credentials provided

    try:
        with open(path, 'r', encoding='utf-8') as f:
            creds = ConfigDto.from_dict(json.load(f))
    except (KeyError, json.JSONDecodeError) as e:
        print(f"🔴 credentials.json Formatfehler: {e}")
        print("Erwartet: {\"username\": \"deinname\", \"token\": \"ghp_...\"}")
        return ConfigDto(None, None)

    # The untouched template counts as no credentials
    if creds.token == EXAMPLE_CREDENTIALS.token or creds.username == EXAMPLE_CREDENTIALS.username:
        return ConfigDto(None, None)
    return creds

def load_local_data() -> CatalogueDto:
    cache_file = Path().cache_path()
    if os.path.exists(cache_file):
        with open(cache_file, 'r', encoding='utf-8') as f:
            return CatalogueDto.from_dict(json.load(f))
    return CatalogueDto.create_empty()

def load_current_data() -> CatalogueDto:
    # The editor starts from the version on GitHub, so a save never builds on an old catalogue.
    # Changes that were only saved locally stay until they are published.
    local = load_local_data()
    if local.etag == "local-only":
        print("⚠️ Lokale, noch nicht veröffentlichte Änderungen geladen")
        return local

    try:
        current = __get_current_katalog(None)
    except requests.RequestException as e:
        print(f"🔴 GitHub nicht erreichbar, lokaler Katalog v{local.version} geladen: {e}")
        return local

    __write_to_json(current, Path().cache_path())
    print(f"🟢 Katalog v{current.version} von GitHub geladen")
    return current

def save_and_commit(catalogue: CatalogueDto,
                    progress: Callable[[int, str], None] = lambda percent, step: None
                    ) -> tuple[str, str]:
    # returns the status and the error message of a failed upload:
    # "online" (published), "local" (no credentials)
    # or "local_fallback" (upload failed, saved locally instead)
    creds = load_credentials()

    # Fallback - but in this case the automatic distribution of
    # the updated version does not work, as the katalog is only stored locally
    if not creds.username or not creds.token:
        __save_local(catalogue)
        return "local", ""

    try:
        __upload_github(catalogue, creds.token, progress)
        return "online", ""
    except requests.HTTPError as e:
        error = __github_error(e.response)
        print(f"🔴 GitHub Error: {error}")
    except Exception as e:
        error = str(e)
        print(f"🔴 Error: {error}")

    # keeping the changes on this computer, so they are not lost when the editor is closed
    __save_local(catalogue)
    return "local_fallback", error

def __create_new_katalog(katalog: CatalogueDto,
                  local_only: bool = True,
                  current_katalog: CatalogueDto | None = None) -> CatalogueDto:
    new_version = (999 if local_only
                   else (current_katalog.version + 1 if current_katalog else 999))

    new_katalog = CatalogueDto(
        version=new_version,
        last_updated=datetime.now().isoformat(),
        etag="local-only" if local_only else f'W/"{hash(str(katalog))}"',
        total_tasks=count_tasks(katalog),
        size=len(json.dumps(katalog.to_dict()).encode('utf-8')),
        fields=katalog.fields
    )
    return new_katalog

def __to_json(katalog: CatalogueDto) -> str:
    # same format as the file on GitHub, so a commit only shows the real changes
    return json.dumps(katalog.to_dict(), indent=2, ensure_ascii=False)

def __write_to_json(katalog: CatalogueDto, path: str) -> None:
    with open(path, 'w', encoding='utf-8') as f:
        f.write(__to_json(katalog))

def __save_local(catalogue: CatalogueDto) -> None:
    print("⚠️  Keine GitHub-Credentials → Nur lokal speichern")
    local_path = Path().cache_path()
    os.makedirs(os.path.dirname(local_path), exist_ok=True)

    new_catalogue = __create_new_katalog(catalogue)

    __write_to_json(new_catalogue, local_path)

    print(f"🟢 Lokal gespeichert: {local_path}")
    print(f"📊 {count_tasks(new_catalogue)} Aufgaben")

def __github(method: str, token: str | None, accept: str, **kwargs) -> requests.Response:
    headers = {"Accept": accept, "X-GitHub-Api-Version": "2026-03-10"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = requests.request(method, API_URL, headers=headers, verify=VERIFY_SSL, **kwargs)
    response.raise_for_status()
    return response

def __github_error(response: requests.Response) -> str:
    try:
        message = response.json()["message"]
    except (ValueError, KeyError):
        message = response.text[:300]
    error = f"GitHub {response.status_code}: {message}"
    if response.status_code in (401, 403, 404):
        return ("GitHub hat die Zugangsdaten abgelehnt "
                f"(Token falsch, abgelaufen oder ohne Schreibrecht).\n{error}")
    return error

def __get_current_katalog(token: str | None) -> CatalogueDto:
    # The API instead of raw.githubusercontent.com, which serves an old copy
    # for up to 5 minutes after a commit
    response = __github('GET', token, 'application/vnd.github.raw+json', params={'ref': 'main'}, timeout=30)
    return CatalogueDto.from_dict(response.json())

def __upload_github(katalog: CatalogueDto,
                    token: str,
                    progress: Callable[[int, str], None]
                    ) -> None:
    # progress(percent, step) shows each step in the editor's progress bar
    progress(10, "Aktuelle Version wird abgefragt")
    # sha names the file version this upload replaces: GitHub refuses the upload if someone
    # changed the file in the meantime. Above 1 MB the API sends it without the content.
    sha = __github('GET', token, 'application/vnd.github.object+json', params={'ref': 'main'}, timeout=30).json()['sha']
    new_katalog = __create_new_katalog(katalog,
                                       local_only=False,
                                       current_katalog=__get_current_katalog(token))

    aufgaben_count = count_tasks(new_katalog)
    progress(40, f"Version {new_katalog.version} wird auf GitHub hochgeladen")
    __github('PUT', token, 'application/vnd.github+json', timeout=120, json={
        'message': f"Update Aufgabenkatalog v{new_katalog.version} - {aufgaben_count} Aufgaben",
        'content': base64.b64encode(__to_json(new_katalog).encode('utf-8')).decode(),
        'sha': sha,
        'branch': 'main',
    })
    print(f"🟢 SUCCESS v{new_katalog.version}! ({aufgaben_count} tasks)")

    # updating the local cache as well, so the editor works with this version when GitHub is not reachable
    __write_to_json(new_katalog, Path().cache_path())

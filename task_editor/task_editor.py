import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# regex pattern used for finding the predecessor id for auto-id generation
import re
import shutil

# both used for handling file permissions during cleanup of temp repos
import stat

# used for pushing repo via subprocess
import subprocess
import time
from datetime import datetime
from typing import Callable

import requests
from dtos import *
from program_logic.path import Path
from program_logic.version_check import CATALOGUE_REPO, VERIFY_SSL, VersionCheck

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
    # Writable folder for credentials.json and the temp repos. The exe uses its own folder,
    # so the token is never bundled and no repo ends up in PyInstaller's temp folder.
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

def save_and_commit(catalogue: CatalogueDto,
                    repo_path_base: str ="temp_repo",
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

    username = creds.username
    token = creds.token
    try:
        __upload_github(catalogue, username, token, repo_path_base, progress)
        return "online", ""
    except subprocess.CalledProcessError as e:
        error = (e.stderr or str(e)).strip()
        # GitHub rejected the token, so git asked for a login it is not allowed to prompt for
        if 'could not read Username' in error:
            error = ("GitHub hat die Zugangsdaten abgelehnt "
                     f"(Token falsch, abgelaufen oder ohne Schreibrecht).\n{error}")
        print(f"🔴 Git Error: {error}")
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

def __write_to_json(katalog: CatalogueDto, path: str) -> None:
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(katalog.to_dict(), f, indent=2, ensure_ascii=False)

def __save_local(catalogue: CatalogueDto) -> None:
    print("⚠️  Keine GitHub-Credentials → Nur lokal speichern")
    local_path = Path().cache_path()
    os.makedirs(os.path.dirname(local_path), exist_ok=True)

    new_catalogue = __create_new_katalog(catalogue)

    __write_to_json(new_catalogue, local_path)

    print(f"🟢 Lokal gespeichert: {local_path}")
    print(f"📊 {count_tasks(new_catalogue)} Aufgaben")

def __get_current_katalog() -> CatalogueDto | None:
    response = requests.get(VersionCheck.RAW_URL, timeout=10, verify=VERIFY_SSL)
    return CatalogueDto.from_dict(response.json())

# git is a console program, without this flag the windowed exe opens a terminal for every call
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)

def __clone_git_repo(target_repo_path: str) -> None:
    print("🔄 Cloning fresh repo...")
    clone_cmd = [
        'git', '-c', f'http.sslVerify={str(VERIFY_SSL).lower()}', 'clone',
        '--depth=1', '--single-branch', '-b', 'main',
        f'https://github.com/{CATALOGUE_REPO}.git',
        target_repo_path
    ]

    subprocess.run(clone_cmd, capture_output=True, text=True, check=True, timeout=30, creationflags=NO_WINDOW)
    print("✅ Repo cloned!")

def __git(repo_path: str, *args: str, **kwargs) -> None:
    # stderr is kept, so a failed upload can show git's own message
    subprocess.run(['git', '-C', repo_path, *args],
                   capture_output=True, encoding='utf-8', errors='replace', check=True,
                   creationflags=NO_WINDOW, **kwargs)

def __commit_git_repo(repo_path: str, username: str, commit_msg: str) -> None:
    __git(repo_path, 'config', 'http.sslVerify', str(VERIFY_SSL).lower())
    __git(repo_path, 'config', 'user.name', username)
    __git(repo_path, 'config', 'user.email', f'{username}@users.noreply.github.com')

    __git(repo_path, 'add', 'Aufgabenkatalog.json')
    __git(repo_path, 'commit', '-m', commit_msg)

def __push_git_repo(repo_path: str, username: str, token: str) -> None:
    # Git reads no token from the environment by itself, so it is passed as an HTTP header
    # via environment config (not visible in the process list or the repo's .git/config).
    # The emptied credential.helper keeps a credential manager on the PC out of it,
    # so only credentials.json counts.
    auth = base64.b64encode(f"{username}:{token}".encode()).decode()
    push_env = os.environ.copy()
    push_env.update({
        'GIT_TERMINAL_PROMPT': '0',
        'GIT_CONFIG_COUNT': '2',
        'GIT_CONFIG_KEY_0': 'http.https://github.com/.extraheader',
        'GIT_CONFIG_VALUE_0': f'Authorization: Basic {auth}',
        'GIT_CONFIG_KEY_1': 'credential.helper',
        'GIT_CONFIG_VALUE_1': '',
    })
    __git(repo_path, 'push', 'origin', 'main', env=push_env, timeout=60)

def __upload_github(katalog: CatalogueDto,
                    username: str,
                    token: str,
                    repo_path_base: str,
                    progress: Callable[[int, str], None]
                    ) -> None:
    # progress(percent, step) shows each step in the editor's progress bar
    repo_path = os.path.join(editor_dir(), f'{repo_path_base}_{int(time.time())}')
    print(f"📁 temp-repo: {repo_path}")

    progress(5, "Aktuelle Version wird abgefragt")
    new_katalog = __create_new_katalog(katalog,
                                       local_only=False,
                                       current_katalog=__get_current_katalog())

    # no cleanup problems, as the programm is always cloned freshly
    progress(20, "Aufgabenkatalog wird heruntergeladen")
    __clone_git_repo(repo_path)

    progress(50, f"Version {new_katalog.version} wird erstellt")
    json_path = os.path.join(repo_path, 'Aufgabenkatalog.json')
    __write_to_json(new_katalog, json_path)

    aufgaben_count = count_tasks(new_katalog)
    commit_msg = f"Update Aufgabenkatalog v{new_katalog.version} - {aufgaben_count} Aufgaben"
    __commit_git_repo(repo_path, username, commit_msg)
    progress(65, f"Version {new_katalog.version} wird auf GitHub hochgeladen")
    __push_git_repo(repo_path, username, token)
    print(f"🟢 SUCCESS v{new_katalog.version}! ({aufgaben_count} tasks)")
    progress(95, "Aufräumen")

    # updating the local cache as well, otherwise the editor would load the old version on its next start
    __write_to_json(new_katalog, Path().cache_path())

    # now cleaning up old temp_repos, but keeping the latest 2 locally for safety
    cleanup_old_temps(os.path.dirname(repo_path), repo_path_base)

def __on_rm_error(func, path: str, _) -> None: # type: ignore
    # removing writing protection, and retrying if the file should be locked
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception as e:
        print(f"⚠️ Konnte {path} trotz chmod-Approach nicht löschen: {e}")

def cleanup_old_temps(base_dir: str, prefix: str) -> None:
    try:
        temps = [d for d in os.listdir(base_dir) if d.startswith(prefix + '_')]

        if len(temps) <= 2:
            print("\nKein Cleanup nötig, nur wenige temp_repos gefunden.")
            return

        temps.sort(key=lambda x: os.path.getmtime(os.path.join(base_dir, x)), reverse=True)
        to_delete = temps[2:]

        for old_dir in to_delete:
            old_path = os.path.join(base_dir, old_dir)

            # 1. setting write permissions recursively for all files and folders inside the old temp repo
            for root, dirs, files in os.walk(old_path):
                for name in dirs + files:
                    p = os.path.join(root, name)
                    try:
                        os.chmod(p, stat.S_IWRITE)
                    except Exception as e:
                        print(f"⚠️ Schreibschutz konnte nicht entfernt werden {p}: {e}")

            # 2. waiting if the file is still locked by another process (e.g. git)
            time.sleep(0.2)
            # 3. rmtree with debugging if it fails
            try:
                shutil.rmtree(old_path, onexc=__on_rm_error) # type: ignore
                print(f"✅ Gelöscht: {old_dir}")
            except Exception as e:
                print(f"❌ Konnte {old_dir} nicht löschen: {e}")
    except Exception as e:
        print(f"⚠️ Cleanup-Fehler: {e}")

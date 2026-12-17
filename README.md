# Rechtschreiblerntool

## Installation for users

The application is a Windows desktop application. A Python installation is only
needed when running the source code. For a built `.exe`, copy the executable to
the target computer and start it normally.

The task catalogue is loaded from the GitHub repository
`orphcvs/Aufgabenkatalog`. The application uses the local file
`program_logic/json_cache.json` as an offline cache. The first source checkout
must therefore contain this cache, or the catalogue must be downloaded once
before starting the application. Internet access is required to download a
new catalogue version.

## Development setup

Install the following prerequisites:

- Python 3.10 or newer
- Git, if you use the task editor or need to clone/update the catalogue
- Internet access for downloading the catalogue and Python packages

Open PowerShell in the directory containing `main.py` and run:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If PowerShell prevents activation, run the commands from `venv\Scripts\activate.bat`
in Command Prompt instead, or activate the environment using the VS Code Python
interpreter selector.

## Catalogue and Git requirement

Normal users do not need Git to read the catalogue. The application reads the
cached JSON file and can download the published `Aufgabenkatalog.json` over
HTTPS. Git is required for the task editor's publish workflow because the
editor clones the catalogue repository, commits the changed JSON file, and
pushes the commit to the `main` branch.

Verify that Git is installed and available on `PATH`:

```powershell
git --version
```

If the cache is missing, the application shows a warning and cannot display
tasks until a valid catalogue cache is available. Do not delete
`program_logic/json_cache.json` unless you intend to recreate the local cache.

## Task editor configuration

The task editor can save changes locally without GitHub credentials. To publish
changes to GitHub, it reads `credentials.json` with this content:

```json
{
	"username": "your_github_username",
	"token": "your_github_token"
}
```

Place the file in `task_editor\` when running the source code, or beside
`Aufgabeneditor.exe` when using the executable. If it is missing, the editor
creates a template there on the first save and shows where it is and how to
fill it in.

Use a fine-grained token that can only write to the catalogue repository:

1. Open
   `https://github.com/settings/personal-access-tokens/new?name=Aufgabeneditor&target_name=USERNAME&expires_in=366&contents=write`
   while logged in as the owner of `USERNAME/Aufgabenkatalog`. This fills in
   the name, a one-year expiry and the permission "Contents: Read and write".
2. Under "Repository access" choose "Only select repositories" and select
   `Aufgabenkatalog`.
3. Generate the token and put it into `credentials.json`. It starts with
   `github_pat_`.

The token cannot read or change any other repository. Keep `credentials.json`
private and never commit it. The editor also needs the Git executable
available on `PATH`.

## Build a Windows executable

Install the dependencies first, including PyInstaller:

```powershell
venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

From the project directory, build the executable with the venv Python, so
matplotlib and python-docx are bundled. Do not add `task_editor` here, it
holds `credentials.json`:

```powershell
venv\Scripts\python.exe -m PyInstaller --clean --onefile --windowed --name "RechtschreibTool" --add-data "assets;assets" --add-data "gui;gui" --add-data "program_logic;program_logic" --add-data "dtos;dtos" --icon "assets/srhIcon.ico" --hidden-import "gui.field_checkbox" --hidden-import "program_logic.task_logic" main.py
```

The result is written to `dist\RechtschreibTool.exe`. The writable catalogue
cache is stored beside the executable. If the bundled cache is not available,
the executable starts without tasks and displays a warning.

### Build the task editor

Build the editor as a separate executable. Run this command from the project
directory:

```powershell
venv\Scripts\python.exe -m PyInstaller --clean --onefile --windowed --name "Aufgabeneditor" --add-data "assets;assets" --add-data "program_logic;program_logic" --add-data "gui;gui" --add-data "dtos;dtos" --icon "assets\srhIcon.ico" --hidden-import "task_editor.gui" --hidden-import "task_editor.task_editor" task_editor\gui.py
```

The result is written to `dist\Aufgabeneditor.exe`. The editor needs a
catalogue cache to load tasks. Git must be installed and available on `PATH`
to publish changes. This build contains no credentials: every user places
their own `credentials.json` beside the executable.

To compile `task_editor\credentials.json` into the editor, so it can publish
without a file beside it, add this to the command above:

```powershell
--add-data "task_editor\credentials.json;task_editor"
```

A `credentials.json` beside the executable still takes priority. Anyone who
has this executable can extract the token from it, so only build it with the
fine-grained token described above, never with a token that can access other
repositories, and never upload this executable anywhere public. If it gets
lost, delete the token on GitHub and build again with a new one.

## Project structure

### assets
Images, icons, and the PDF used by the application.

### dtos
Data-transfer objects for catalogues, fields, subfields, and tasks.

### gui
The main Tkinter interface and its widgets.

### program_logic
Catalogue loading, cache handling, path handling, and task logic.

### task_editor
The catalogue editor and its optional GitHub publishing workflow.

### documentation
Development notes and project documentation.
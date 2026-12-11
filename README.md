# Watchman CI

Watchman CI watches your GitHub repo, tests every push with Jenkins, and reports the result to your team's Webex space.

## Architecture

```
 git push
    |
    v
 GitHub webhook  ---->  Jenkins job (Jenkinsfile)
                           |
                           |  1. python -m unittest discover -v
                           |  2. python notify.py --status SUCCESS|FAILURE ...
                           v
                        notify.py
                           |-- github_client   gets author, message and link for the commit
                           |-- notifier        builds the markdown message
                           |-- webex_client    posts the message to the Webex space
                           '-- history         keeps a log of builds and the pass rate
                           |
                           v
                        Webex space gets SUCCESS or FAILURE with the commit details
```

All settings come from environment variables, read through `config.get_setting()`.

## Setup

Requires Python 3.12.

```bash
git clone https://github.com/MokaLatte3/WatchmanCI
cd WatchmanCI
python -m venv .venv
```

Activate the virtual environment:

```bash
# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate
```

Install the one dependency:

```bash
pip install -r requirements.txt
```

## Running the tests

From the repo root:

```bash
python -m unittest discover -v
```

Jenkins runs exactly this command. The tests use `unittest.mock` only, so they make no network calls,
read no real environment variables and write no real files.

## Running notify.py

```bash
python notify.py --status SUCCESS --job watchman-ci --build 42 --branch main \
    --sha a1b2c3d4e5f60718293a4b5c6d7e8f9012345678 --duration-ms 12850 \
    --url http://jenkins.example.com/job/watchman-ci/42/
```

| Argument | Meaning |
|---|---|
| `--status` | `SUCCESS` or `FAILURE` |
| `--job` | Jenkins job name |
| `--build` | Build number |
| `--branch` | Branch that was built |
| `--sha` | Full 40-character commit SHA |
| `--duration-ms` | Build time in milliseconds |
| `--url` | Link to the Jenkins build page |

| Exit code | Meaning |
|---|---|
| 0 | Webex message sent |
| 1 | Message not sent |
| 2 | Bad arguments |

In Jenkins, the `Jenkinsfile` runs `notify.py` after the tests and fills the arguments from the
build variables `JOB_NAME`, `BUILD_NUMBER`, `GIT_BRANCH`, `GIT_COMMIT`, `currentBuild.duration`
and `BUILD_URL`. A problem sending the message never fails the build.

## Environment variables

| Variable | Required | Example | Used for |
|---|---|---|---|
| `WEBEX_TOKEN` | Yes | *(bot access token)* | Authenticates the Webex bot |
| `WEBEX_ROOM_ID` | Yes | `Y2lzY29zcGFyazovL3VzL1JPT00v...` | The Webex space that receives messages |
| `GITHUB_REPO` | Yes | `MokaLatte3/WatchmanCI` | Repository to look commits up in |
| `GITHUB_TOKEN` | No | *(personal access token)* | Only needed for a private repo or more than 60 GitHub API calls per hour |

Set them for a local run:

```bash
# Windows (PowerShell)
$env:WEBEX_TOKEN = "your-token"

# Linux / macOS
export WEBEX_TOKEN="your-token"
```

Never commit tokens. In Jenkins, store them as credentials (see below).

To get the Webex values: create a bot at developer.webex.com, copy its access token, add the bot to
your space, then find the space's room ID with the "List Rooms" API on the same site.

## Jenkins and webhook setup

1. Install Jenkins and Python 3.12 on the same Windows machine. The `Jenkinsfile` uses `bat`
   steps and calls Python 3.12 by its full path, so update that path if yours is different.
2. In **Manage Jenkins > Plugins**, make sure these are installed: Git, GitHub, Pipeline,
   Credentials Binding.
3. In **Manage Jenkins > Credentials**, add three **Secret text** credentials:

   | Credential ID | Secret |
   |---|---|
   | `webex-token` | The Webex bot access token |
   | `webex-room-id` | The Webex room ID |
   | `github-token` | A read-only GitHub personal access token |

   `GITHUB_REPO` is already set to `MokaLatte3/WatchmanCI` inside the `Jenkinsfile`.
   All three credentials must exist, or the notify step is skipped.
4. Create the job: **New Item > Pipeline**, name it `watchman-ci`.
   - **Build Triggers:** tick **GitHub hook trigger for GITScm polling**.
   - **Pipeline:** Definition **Pipeline script from SCM**, SCM **Git**, repository URL
     `https://github.com/MokaLatte3/WatchmanCI`, branch `*/main` (or `**` to build every
     branch), Script Path `Jenkinsfile`.
5. In the GitHub repo, go to **Settings > Webhooks > Add webhook**:
   - **Payload URL:** `http://<jenkins-host>:8080/github-webhook/` (keep the trailing slash)
   - **Content type:** `application/json`
   - **Events:** Just the push event
   - Tick **Active** and save.
6. GitHub must be able to reach Jenkins. If Jenkins runs on a laptop or home network, expose it
   with a tunnel such as `ngrok http 8080` and use the tunnel URL in the webhook.
7. Push a commit. The webhook's **Recent Deliveries** tab should show a 200 response, Jenkins
   should start a build, and the Webex space should get a SUCCESS or FAILURE message.

## Project structure

```
WatchmanCI/
|-- config.py            Reads settings from environment variables
|-- github_client.py     Gets commit author, message and link from the GitHub API
|-- webex_client.py      Posts a message to a Webex space
|-- notifier.py          Builds the markdown build message
|-- history.py           Saves builds to build_history.json and computes pass-rate stats
|-- notify.py            Command-line entry point that Jenkins calls
|-- Jenkinsfile          Jenkins pipeline: runs the tests, then notify.py
|-- requirements.txt     Python dependencies (requests)
|-- README.md
|-- .gitignore
'-- tests/
    |-- __init__.py
    |-- test_config.py
    |-- test_github_client.py
    |-- test_webex_client.py
    |-- test_notifier.py
    |-- test_history.py
    |-- test_notify.py
    '-- test_integration.py   End-to-end run with every network call mocked
```
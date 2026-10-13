# Central Authentication System (CAS)


## Setting Up Development Environment

### Basic Requirements

- Python>=3.10
- Docker
- Postgresql
- Django

#### Clone this repository to your local machine
Navigate to the directory where you want to keep this project on you local machine
and clone the project repository with this command:

```
git clone git@github.com:FredDoe/veryfy-cas.git
```

**Create a virtual environment and install project dependencies with `pipenv` in the horux_backend directory**
Change your directory into the project root and create a virtual environment using the default Python `venv` module:
```
python -m venv venv
```

**Activate the virtual environment**

    - **LINUX/MAC**
    ```bash
    source venv/bin/activate
    ```

    - **WINDOWS**
    - **CMD**
        ```CMD
        .\venv\Scripts\activate
        ```
    - **BASH**
        ```bash
        source venv/Scripts/activate/
        ```

**Install The Dependencies**
```bash
pip install -r requirements.txt
```

**Terminating the virtual environment**
When you are done with everything and wish to kill the virtual environment, run

```
deactivate
```

**Run the server**

```
python manage.py runserver
```

# Running and Testing VeryfyDjangoBackend (PKIG App) in Development Container

To run and test the application, Docker Desktop is required. 
When you're ready, start your application by running:

- Terminal 1

```
docker compose up --build
```

Running this for the first time may take a little longer to create the image, database to be ready to accept connection, and the server to start.
Wait until the containers are created and running.

- Terminal 2

```
docker-compose exec veryfygovtpki_backend-server-1 python manage.py migrate
```


## Environment Variables File
Create a `.env` file in the project's root directory. This `.env` will hold environment variables for local development but these variables must conform to their usage in the project. Your file must have this variables with their specific values:

```
DBNAME=""
DBPASS=""
DBUSER=""
DBPORT=""
DBHOST=""
DEV=1
STAGE=0
PROD=0
ALLOWED_HOSTS=""
SECRET=""
SERVER_EMAIL=""
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = "587"
EMAIL_HOST_USER = ""
EMAIL_HOST_PASSWORD = ""
EMAIL_USE_TLS = True
EMAIL_USE_SSL = False

# DEFAULT EMAIL CONFIGURATIONS
DEFAULT_FROM_EMAIL = ""
SERVER_EMAIL = ""
```

NOTE: The values of these variables will be provided by the specific developer. THe database port number (DBPORT) should match the port number used by postgres on your device.



## drf_spectacular

Now, you can access the API documentation at `http:127.0.0.1:8000/api/documentation/` in your browser.



# Automated Testing Guide

This project uses **pytest** and **pytest-django** for running automated tests. Below is an overview of the test cases implemented so far.

## 🔹 Running Tests  
Before running tests, ensure all dependencies are installed:

```bash
pytest
```

# Commit Message Guidelines

## Commit Message Format
All commit messages must follow this format:
```bash
<type>: <message>
```


## When to Use Each Type

### 1. `fix:`
Use `fix:` when you are fixing a bug in the code. This indicates that a certain issue has been resolved and functionality has been corrected.

Example:
fix: correct book request validation logic


### 2. `feat:`
Use `feat:` when you are adding a new feature to the codebase. This highlights new functionality that did not exist before.

Example:
fix: correct book request validation logic


### 3. `chore:`
Use `chore:` for minor tasks and maintenance updates that do not change functionality. This includes dependency updates, code formatting, and refactoring.

Example:
chore: update dependencies and improve test coverage


### 4. `test:`
Use `test:` when adding or updating test cases. This ensures that testing changes are clearly distinguished from feature updates or bug fixes.

Example:
test: add test cases for BookRequestService


### 5. `grunt:`
Use `grunt:` for tasks related to build processes, automation, and tooling. This includes updates to CI/CD pipelines and task runners.

Example:
grunt: optimize build process for faster deployments


Following these commit conventions ensures a clean and understandable commit history, making it easier to track changes and collaborate effectively.


## CELERY
Run Celery

Start Redis (in a separate terminal):

redis-server


Run workers:

celery -A pkig worker -l info


Run scheduler (beat):

celery -A pkig beat -l info


Or run both together:

celery -A pkig worker -B -l info



---
## FORMATTING THE CODE WITH RUFF
Before every push, you must run:
```bash
ruff format --check
```

then run:
```bash
ruff check
```
>This is very important as it is required for the CI tests when submitting a PR


## Run Tests
Before pushing, try running the tests locally first

```bash
python manage.py test --verbosity 2
```

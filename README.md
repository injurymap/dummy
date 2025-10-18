# Project Initialization

The project should be run in VS Code Dev Container. (Ctrl + Shift + P > Reopen Folder in Dev Container)

1. Create local database with (run inside the Postgres docker container) if does not exist:

```
su - postgres
createdb postgres
```

2. Initialize DB scheme:

```
flask db upgrade
```

3. Install pytest package if not installed

```
Pip install pytest
```

4. Run application from VS Code "Run and Debug" tab - "Python: Flask"


# Environment
Create a .env file that contains:
DATABASE_URL=postgres://postgres:postgres@localhost:5432/postgres
FLASK_ENV=development
FLASK_APP=app
FLASK_RUN_PORT=8000
PARTNER_KEY=partner-secret-123
ADMIN_KEY=admin-secret-456

Everything else is in the documentation file.
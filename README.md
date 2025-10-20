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
pip install pytest
```

4. Run application from VS Code "Run and Debug" tab - "Python: Flask"


# Environment

Create a .env file that contains:

```
DATABASE_URL=postgres://postgres:postgres@localhost:5432/postgres
FLASK_ENV=development
FLASK_APP=app
FLASK_RUN_PORT=8000
# Mock API keys (for demo only)
PARTNER_KEY=partner-secret-123
ADMIN_KEY=admin-secret-456
```

# Example requests

A few curl examples are provided below:

a) Successful create referral: 

```
curl -X POST http://127.0.0.1:8000/api/v1/referrals -H "Content-Type: application/json" -H "x-api-key: partner-secret-123" -d "{\"partner_name\": \"partner-secret-123\", \"patient_email\": \"dtu@dtu.dk\", \"valid_to\": \"2025-12-31T23:59:59Z\", \"referral_code\": \"TESTTEST\", \"notes\": \"First-time patient\"}" 
```

b) Wrong api key: 

```
curl -X POST http://127.0.0.1:8000/api/v1/referrals -H "Content-Type: application/json" -H "x-api-key: partner-secret" -d "{\"partner_name\": \"partner-secret-123\", \"patient_email\": \"dtu@dtu.dk\", \"valid_to\": \"2025-12-31T23:59:59Z\", \"notes\": \"First-time patient\"}" 
```

c) Successful create appointment: 

```
curl -X POST http://127.0.0.1:8000/api/v1/appointments -H "Content-Type: application/json" -H "x-api-key: partner-secret-123" -d "{\"referral_code\": \"TESTTEST\", \"start_at\": \"2025-11-18T07:00:00Z\", \"end_at\": \"2025-11-18T08:00:00Z\", \"created_by\": \"partner\"}" 
```

d) Unsuccessful create appointment: 

```
curl -X POST http://127.0.0.1:8000/api/v1/appointments -H "Content-Type: application/json" -H "x-api-key: partner-secret-123" -d "{\"referral_code\": \"TESTTEST\", \"start_at\": \"2025-10-18T07:00:00Z\", \"end_at\": \"2025-10-18T08:00:00Z\", \"created_by\": \"partner\"}" 
```

e) List appointments as partner: 

```
curl -X GET http://127.0.0.1:8000/api/v1/appointments -H "x-api-key: partner-secret-123" 
```

f) List with a referral code filter as partner:

```
curl -X GET http://127.0.0.1:8000/api/v1/appointments?referralCode=TESTTEST -H "x-api-key: partner-secret-123" 
```

g) List appointments as admin: 

```
curl -X GET http://127.0.0.1:8000/api/v1/appointments -H "x-api-key: admin-secret-456" 
```

h) List second page as admin: 

```
curl -X GET http://127.0.0.1:8000/api/v1/appointments?page=2 -H "x-api-key: admin-secret-456" 
```

# Testing

Testing is done in the project using pytest and flasks test client. To run the tests, pytest needs to be installed, then run this command in bash:

```
pytest -s -v 
```

# Notes on future improvements
I would improve:

•	The partner API key logic. I would create a new DB table that would have a FK user.id column pointing to a user table and the appropriate API key column, for example. This would allow dynamic authentication as opposed to the hardcoded auth logic that is implemented in this project. Because in reality, each partner has his own API key.

•	Logging. Errors need to be logged, also perhaps the http request/response data.

•	Pytest testing.  The GET endpoint’s authentication doesn’t work properly with the current implementation of the testing environment(tests.conftest.py) and the single hardcoded partner API key. This problem is only in the testing environment because the DB used in testing environment is an in-memory DB. That means all appointments are created with only one partner API key, so it is impossible to have multiple appointments from more than one partner. But in manual testing using e.g. Postman, where the SQL alchemy Postgres DB is used, everything works fine.

•	The DB tables. As i mentioned, i think all of the columns in the tables i created are relevant, but i feel like there are a bit too many columns in the tables, and in general, we want to have as few columns as possible to save space. So the concern is the amount of information stored and how much space does it take to store it.
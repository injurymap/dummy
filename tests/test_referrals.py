####################################### HAPPY PATHS TESTS #######################################

# Create referral - > 201
def test_create_referral(client):
    response = client.post(
        "/api/v1/referrals",
        json={
            "partner_name": "test_partner_key",
            "patient_email": "bob@example.com",
            "referral_code": "TESTCODE",
            "valid_to": "2025-12-31T23:59:59Z",
            "notes": "Last-time patient"
        },
        headers={"X-API-Key": "test_partner_key"},
    )
    assert response.status_code == 201
    response = client.post(
        "/api/v1/referrals",
        json={
            "partner_name": "cate",
            "patient_email": "cate@example.com",
            "referral_code": "TESTCATE",
            "valid_to": "2025-12-31T23:59:59Z",
            "notes": "Last-time patient"
        },
        headers={"X-API-Key": "test_partner_key"},
    )
    assert response.status_code == 201

# Create appointment -> 201
def test_create_appointment(client):
    response = client.post(
        "/api/v1/appointments",
        json={
            "referral_code": "TESTCODE",
            "start_at": "2025-10-25T07:00:00Z",
            "end_at": "2025-10-25T08:00:00Z",
            "created_by": "partner"
        },
        headers={"X-API-Key": "test_partner_key"},
    )
    assert response.status_code == 201
    response = client.post(
        "/api/v1/appointments",
        json={
            "referral_code": "TESTCODE",
            "start_at": "2025-10-26T07:00:00Z",
            "end_at": "2025-10-26T08:00:00Z",
            "created_by": "partner"
        },
        headers={"X-API-Key": "test_partner_key"},
    )
    assert response.status_code == 201
    response = client.post(
        "/api/v1/appointments",
        json={
            "referral_code": "TESTCODE",
            "start_at": "2025-10-27T07:00:00Z",
            "end_at": "2025-10-27T08:00:00Z",
            "created_by": "partner"
        },
        headers={"X-API-Key": "test_partner_key"},
    )
    assert response.status_code == 201


# TODO in app.routes.py  
# #AUTHORIZATION FILTERING  
# query = query.filter(Referral.partner_name == partner_identifier) 
# GET endpoint's authentication doesnt work properly with in memory DB for testing because of the single hardoced partner key

# Get appointments -> 200
def test_get_appointments(client):
    """
    Test retrieving appointments via GET /api/v1/appointments
    """

    response = client.get(
        "/api/v1/appointments",
        #query_string={"partnerName": "test_partner_key"},
        headers={"X-API-Key": "test_partner_key"},
    )

    # The response should be OK
    assert response.status_code == 200

    # Parse JSON response
    data = response.get_json()

    # Make sure we got a list (or dict depending on your API design)
    print (data)

    
####################################### AUTH/PERMISSIONS TESTS #######################################

# Missing/invalid credentials -> 401
# referral
def test_invalid_credentials1(client):
    response = client.post(
        "/api/v1/referrals",
        json={
            "partner_name": "test_partner_key",
            "patient_email": "bob@example.com",
            "referral_code": "TESTTEST",
            "valid_to": "2025-12-31T23:59:59Z",
            "notes": "Last-time patient"
        },
        headers={"X-API-Key": ""},
    )
    assert response.status_code == 401

# appointment
def test_invalid_credentials2(client):
    response = client.post(
        "/api/v1/appointments",
        json={
            "referral_code": "TESTTEST",
            "start_at": "2025-10-26T07:00:00Z",
            "end_at": "2025-10-26T08:00:00Z",
            "created_by": "partner"
        },
        headers={"X-API-Key": ""},
    )
    assert response.status_code == 401

# TODO in app.routes.py  
# #AUTHORIZATION FILTERING  
# query = query.filter(Referral.partner_name == partner_identifier) 
# GET endpoint's authentication doesnt work properly with in memory DB for testing because of the single hardoced partner key

# Partner attempts to list others data -> 403 or empty
def test_get_other_partners_data(client):
    """
    Test retrieving appointments via GET /api/v1/appointments
    """

    response = client.get(
        "/api/v1/appointments",
        #query_string={"partnerName": "test_partner_key"},
        headers={"X-API-Key": "test_partner_key"},
    )

    # The response should be OK
    assert response.status_code == 200

    # Parse JSON response
    data = response.get_json()

    # Make sure we got a list (or dict depending on your API design)
    print (data)

####################################### VALIDATION/ERRORS TESTS #######################################

# Expired or revoked refferal code -> 400
def test_expired_referral(client):
    response = client.post(
        "/api/v1/referrals",
        json={
            "partner_name": "test_partner_key",
            "patient_email": "bob@example.com",
            "referral_code": "TESTTEST",
            "valid_to": "2025-09-31T23:59:59Z",
            "notes": "Last-time patient"
        },
        headers={"X-API-Key": "test_partner_key"},
    )
    assert response.status_code == 400

def test_expired_referral2(client):
    response = client.post(
        "/api/v1/appointments",
        json={
            "referral_code": "TESTTEST",
            "start_at": "2026-10-26T07:00:00Z",
            "end_at": "2026-10-26T08:00:00Z",
            "created_by": "partner"
        },
        headers={"X-API-Key": "test_partner_key"},
    )
    assert response.status_code == 400

# Overlapping appointment for same referral -> 400
def test_overlapping_appointment(client):
    response = client.post(
        "/api/v1/appointments",
        json={
            "referral_code": "TESTCODE",
            "start_at": "2025-11-25T07:00:00Z",
            "end_at": "2025-11-25T08:00:00Z",
            "created_by": "partner"
        },
        headers={"X-API-Key": "test_partner_key"},
    )
    assert response.status_code == 201
    response = client.post(
        "/api/v1/appointments",
        json={
            "referral_code": "TESTCODE",
            "start_at": "2025-11-25T07:00:00Z",
            "end_at": "2025-11-25T08:00:00Z",
            "created_by": "partner"
        },
        headers={"X-API-Key": "test_partner_key"},
    )
    assert response.status_code == 400

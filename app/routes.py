from flask import jsonify, request, Blueprint
from app import db
from app.models import Referral, Appointment, PaymentGuarantee
from app.schemas import ReferralStatus
from app.errors import bad_request
from datetime import datetime
from app.decorators import validate_schema, auth_required
from app import schemas

PATH = "/api/v1"
 
bp = Blueprint("api", __name__)

@bp.route("/", methods=["POST"])
@validate_schema
def check(booking_form: schemas.BookAppointment):
    print(booking_form)
    pg = PaymentGuarantee.query.filter_by(email=booking_form.email).all()
    print(pg)
    return jsonify({"existing_payment_guarantees": len(pg)})

#Default 
@bp.route("/", methods=["GET"])
def health_check():
    return jsonify({"status": "API is running and ready"}), 200

# api/v1/referrals [POST]
@bp.route(f"{PATH}/referrals", methods=["POST"])
@auth_required(roles=['partner', 'admin']) 
@validate_schema
def create_referral(referral: schemas.CreateReferral, **kwargs):
    """
    Endpoint for a Partner to create a new Referral.
    """
    try:

        # Generate a unique referral code if not provided
        if referral.referral_code is None:
            import uuid
            unique_code = str(uuid.uuid4())[:8].upper() 
        else :
            unique_code = referral.referral_code
        # Could catch error here, if referral code already exists

        # Create new referral
        new_referral = Referral (
            partner_name = referral.partner_name,
            patient_email = referral.patient_email,
            referral_code = unique_code,
            valid_from = referral.valid_from,
            valid_to = referral.valid_to,
            notes = referral.notes
        )

        # Save to DB
        db.session.add(new_referral)
        db.session.commit()

    except Exception as e:
        db.session.rollback()
        return bad_request(f"DB error creating referral: {str(e)}")
    
    # Prepare response
    response_data = {
        "referral": {
            "id": new_referral.id,
            "partnerName": new_referral.partner_name,
            "patientEmail": new_referral.patient_email,
            "code": new_referral.referral_code,
            "status": new_referral.status,
            "validFrom": new_referral.valid_from.isoformat() + "Z",
            "validTo": new_referral.valid_to.isoformat() + "Z",
            "notes": new_referral.notes,
            "createdAt": new_referral.created_at.isoformat() + "Z",
            "updatedAt": new_referral.updated_at.isoformat() + "Z"            
        }
    }

    # Send response
    response = jsonify(response_data)
    response.status_code = 201
    return response

# api/v1/appointments [POST]
@bp.route(f"{PATH}/appointments", methods=["POST"])
@auth_required(roles=['partner', 'admin']) 
@validate_schema
def create_appointment(appointment: schemas.CreateAppointment, **kwargs):
    """
    Endpoint for creating a new Appointment using a valid Referral Code.
    """
    # Find referral from provided referral code from DB
    referral = Referral.query.filter_by(referral_code=appointment.referral_code).first()

    # Validate referral existence and status
    if not referral:
        return bad_request("Invalid referral code")
    if referral.status != ReferralStatus.ACTIVE.value:
        return bad_request("Referral code is not active")
    
    # Normalize to naive datetime for datetime comparison
    appointment_start_at = appointment.start_at.replace(tzinfo=None)

    # Check referral validity period
    if referral.valid_to and appointment_start_at >= referral.valid_to:
        return bad_request(f"Appointment start time ({appointment_start_at.isoformat()}) is after the referral expiration ({referral.valid_to.isoformat()}).")
    if appointment_start_at < datetime.utcnow().replace(tzinfo=None):
        return bad_request("Appointment start time must be set in the future")
    if referral.valid_from and appointment_start_at < referral.valid_from:
        return bad_request("Referral code is not yet valid")
    
    # Check that appointment is in the future
    if appointment_start_at < datetime.utcnow().replace(tzinfo=None):
        return bad_request("Appointment must be scheduled in the future.")

    # Check for overlapping appointments for the same referral
    overlapping_appointment = Appointment.query.filter(
        Appointment.referral_id == referral.id,
        Appointment.start_at < appointment.end_at,
        Appointment.end_at > appointment.start_at
    ).first()
    if overlapping_appointment:
        return bad_request("Appointment time overlaps with an existing appointment for this referral")
    
    # Create new appointment
    try:
        new_appointment = Appointment (
            referral_id = referral.id,
            start_at = appointment.start_at,
            end_at = appointment.end_at,
            created_by = appointment.created_by
        )

        # Save to DB
        db.session.add(new_appointment)
        db.session.commit()

    except Exception as e:
        return bad_request(f"DB error creating appointment: {str(e)}")
    
    # Prepare response
    response_data = {
        "appointment": {
            "id": new_appointment.id,
            "referralId": new_appointment.referral_id,
            "startAt": new_appointment.start_at.isoformat() + "Z",
            "endAt": new_appointment.end_at.isoformat() + "Z",
            "status": new_appointment.status,
            "createdBy": new_appointment.created_by,
            "createdAt": new_appointment.created_at.isoformat() + "Z",
            "updatedAt": new_appointment.updated_at.isoformat() + "Z"
        }
    }

    # Send response
    response = jsonify(response_data)
    response.status_code = 201
    return response

# api/v1/appointments [GET]
@bp.route(f"{PATH}/appointments", methods=["GET"])
@auth_required(roles=['partner', 'admin']) 
def get_appointments(current_user_role, partner_identifier):
    """ 
    Endpoint to list all appointments based on role provided.
    """
    # Pagination (page, per_page)
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("perPage", 5))
    except ValueError:
        return bad_request("Invalid pagination parameters. 'page' and 'perPage' must be integers.")

    # Validate pagination values
    if page < 1 or per_page < 1:
        return bad_request("Pagination parameters must be positive integers.")
    
    # Filters
    referral_code = request.args.get("referralCode")
    referral_id = request.args.get("referralId")
    status_filter = request.args.get("appointmentStatus")
    patient_email = request.args.get("patientEmail")
    partner_name = request.args.get("partnerName")
    
    # Date filters (requires ISO 8601 parsing)
    from_str = request.args.get("from")
    to_str = request.args.get("to")

    # Base query
    query = Appointment.query.join(Referral).order_by(Appointment.start_at.desc())
    
    # AUTHORIZATION FILTERING 
    if current_user_role == 'partner':
        # Rule: Partner sees only appointments for referrals they created.
        
        # ASSUMPTION: The 'partner_identifier' (which we passed the API Key) 
        # is a stand-in for the 'partner_name' on the Referral table.
        query = query.filter(Referral.partner_name == partner_identifier)

        # In reality, each partner would have a unique API key mapped to their e.g. partner_name in a separate DB table.
        
    # Filter by Referral Code
    if referral_code:
        query = query.filter(Referral.referral_code == referral_code)

    # Filter by Partner name
    if partner_name:
        query = query.filter(Referral.partner_name == partner_name)
    
    # Filter by referral id
    if referral_id:
        query = query.filter(Appointment.referral_id == referral_id)
    
    # Filter by Status
    if status_filter:
        query = query.filter(Appointment.status == status_filter)

    # Filter by patient email
    if patient_email:
        query = query.filter(Referral.patient_email == patient_email)
    
    # Filter by Start Date After
    if from_str:
        try:
            date_obj = datetime.fromisoformat(from_str.replace('Z', '+00:00'))
            query = query.filter(Appointment.start_at >= date_obj)
        except ValueError:
            return bad_request("Invalid date format for 'startDateAfter'. Use ISO8601.")

    # Filter by Start Date Before
    if to_str:
        try:
            date_obj = datetime.fromisoformat(to_str.replace('Z', '+00:00'))
            query = query.filter(Appointment.start_at < date_obj)
        except ValueError:
            return bad_request("Invalid date format for 'startDateBefore'. Use ISO8601.")

    # Pagination execution
    paginated_results = query.paginate(page=page, per_page=per_page, error_out=False) # error_out=False prevents 404 on empty pages
    appointments = paginated_results.items
    
    # Format results
    formatted_appointments = []
    for appt in appointments:
        # Re-use the ISO format logic for a clean response
        formatted_appointments.append({
            "id": appt.id,
            "referralId": appt.referral_id,
            "referralCode": appt.referral.referral_code,
            "patientEmail": appt.referral.patient_email if appt.referral else None,
            "startAt": appt.start_at.isoformat() + "Z",
            "endAt": appt.end_at.isoformat() + "Z" if appt.end_at else None,
            "status": appt.status,
            "createdBy": appt.created_by
        })

    # Prepare response
    response_data = {
        "data": formatted_appointments,
        "meta": {
            "totalItems": paginated_results.total,
            "totalPages": paginated_results.pages,
            "currentPage": paginated_results.page,
            "perPage": paginated_results.per_page,
            "hasPrev": paginated_results.has_prev,
            "hasNext": paginated_results.has_next,
        }
    }

    # Send response
    response = jsonify(response_data)
    response.status_code = 200  
    return response

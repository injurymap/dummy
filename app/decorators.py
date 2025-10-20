import inspect
import os
from functools import wraps
from flask import request
from pydantic.main import ModelMetaclass
from app.errors import bad_request, forbidden, unauthorized


def validate_schema(func):
    """
    Decorator for route methods which will validate JSON in request
    using a Pydantic model.

    example::

        @api.route('/signup', methods=['POST'])
        @validate_schema()
        def sign_up(user: schemas.UserCreate):
            ...

    The request will be verified based on the UserCreate schema.
    If validation is successfull the function will receive user object as input.
    If validation fails the decorator will return a 400 error with error messages.

    Each endpoint can only have one schema parameter as input.
    """

    def get_and_validate_data():
        """
        Get json data from request and return as dict.
        Works with both old datastructure: {"data": {"attributes": ...}}
        and new: {...}
        """
        try:
            data = request.get_json()
        except:
            data = {}
        if isinstance(data, str):
            raise Exception("Data format should be json not string")
        if (
            data is not None
            and "data" in data
            and isinstance(data["data"], dict)
            and "attributes" in data["data"]
        ):
            return data["data"]["attributes"]
        return data

    @wraps(func)
    def wrapper(*args, **kwargs):
        schema = None
        schema_parameter = None
        func_signature = inspect.signature(func)

        # Loop to find the schema parameter in the function signature
        for parameter in func_signature.parameters:
            if isinstance(
                func_signature.parameters[parameter].annotation, ModelMetaclass
            ):
                # Found the Pydantic schema
                schema_parameter = parameter
                schema = func_signature.parameters[parameter].annotation
                break # Exit loop once schema is found
    
        if schema is None or schema_parameter is None:
            raise Exception("No schema defined for endpoint") 
        
        try:
            # Get data
            new_obj = get_and_validate_data()
            if new_obj is None:
                new_obj = {}
            
        # Filters out extra arguments that might be injected by other decorators
        # Create a dict of data passed by the client/decorators, excluding auth args
            data_for_pydantic = {k: v for k, v in new_obj.items() if k not in kwargs}

        # Assign the validated Pydantic object back to kwargs
            kwargs[schema_parameter] = schema(**data_for_pydantic)
        
        except Exception as e:
            return bad_request(e)
        
        # Passes everything to the next decorator/function
        res = func(*args, **kwargs) 
        return res

    return wrapper

# Helper function to get role and identifier from API key
def get_role_and_id(key):
    """Looks up the key and returns (role, identifier) or (None, None)."""
    if key == os.environ.get("ADMIN_KEY"):
        # For admin, the identifier isn't needed, we pass None
        return "admin", None
    if key == os.environ.get("PARTNER_KEY"):
        # Use the key itself as the partner identifier for mock filtering
        return "partner", key
    return None, None

# Decorator for authentication and role-based access control
def auth_required(roles=None):
    if roles is None:
        roles = []
        
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Extract API key from headers
            key = request.headers.get("X-API-Key")
            
            # Check for missing/invalid credentials (401 - Unauthorized)
            if not key:
                return unauthorized("Missing credentials.")

            role, partner_identifier = get_role_and_id(key)

            if not role:
                return unauthorized("Invalid credentials.")

            # Check for insufficient role (403 - Forbidden)
            if roles and role not in roles:
                return forbidden("Insufficient role permissions.")
            
            # Pass role data to the wrapped function via kwargs
            kwargs['current_user_role'] = role
            kwargs['partner_identifier'] = partner_identifier 
            
            return func(*args, **kwargs)
        return wrapper
    return decorator
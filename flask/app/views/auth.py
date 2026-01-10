from flask_restx import Namespace, Resource
from flask import request
from app.helpers.response import get_success_response, get_failure_response, parse_request_body, validate_required_fields
from app.helpers.decorators import login_required
from common.app_config import config
from common.services import AuthService, PersonService, OAuthClient, LoginMethodService, EmailService
from common.helpers import totp
from common.helpers.exceptions import InputValidationError
from werkzeug.security import check_password_hash

# Create the auth blueprint
auth_api = Namespace('auth', description="Auth related APIs")


@auth_api.route('/test')
class Test(Resource):
    def get(self):
        login_data = {
            "username": "test",
            "password": "test"
        }
        return get_success_response(**login_data)


@auth_api.route('/signup')
class Signup(Resource):
    @auth_api.expect(
        {'type': 'object', 'properties': {
            'first_name': {'type': 'string'},
            'last_name': {'type': 'string'},
            'email_address': {'type': 'string'}
        }}
    )
    def post(self):
        parsed_body = parse_request_body(request, ['first_name', 'last_name', 'email_address'])
        validate_required_fields(parsed_body)

        auth_service = AuthService(config)

        auth_service.signup(
            parsed_body['email_address'],
            parsed_body['first_name'],
            parsed_body['last_name']
        )
        return get_success_response(message="User signed up successfully and verification email is sent.")


@auth_api.route('/login')
class Login(Resource):
    @auth_api.expect(
        {'type': 'object', 'properties': {
            'email': {'type': 'string'},
            'password': {'type': 'string'},
            'totp_code': {'type': 'string'},
            'backup_code': {'type': 'string'}
        }}
    )
    def post(self):
        parsed_body = parse_request_body(request, ['email', 'password', 'totp_code', 'backup_code'])
        # Only validate email and password as required
        validate_required_fields({'email': parsed_body.get('email'), 'password': parsed_body.get('password')})

        auth_service = AuthService(config)

        # Pass 2FA codes to login method
        totp_code = parsed_body.get('totp_code')
        backup_code = parsed_body.get('backup_code')

        try:
            access_token, expiry = auth_service.login_user_by_email_password(
                parsed_body['email'],
                parsed_body['password'],
                totp_code=totp_code,
                backup_code=backup_code
            )
        except InputValidationError as e:
            # Check if this is a 2FA required error
            if "2FA" in str(e) or "two-factor" in str(e).lower():
                return get_failure_response(message=str(e), requires_2fa=True)
            raise

        person_service = PersonService(config)
        person = person_service.get_person_by_email_address(email_address=parsed_body['email'])

        return get_success_response(person=person.as_dict(), access_token=access_token, expiry=expiry)


@auth_api.route('/forgot_password', doc=dict(description="Send reset password link"))
class ForgotPassword(Resource):
    @auth_api.expect(
        {'type': 'object', 'properties': {
            'email': {'type': 'string'}
        }}
    )
    def post(self):
        parsed_body = parse_request_body(request, ['email'])
        validate_required_fields(parsed_body)

        auth_service = AuthService(config)
        auth_service.trigger_forgot_password_email(parsed_body.get('email'))

        return get_success_response(message="Password reset email sent successfully.")


@auth_api.route(
    '/reset_password/<string:token>/<string:uidb64>',
    doc=dict(description="Update the password using reset password link")
)
class ResetPassword(Resource):
    @auth_api.expect(
        {'type': 'object', 'properties': {
            'password': {'type': 'string'}
        }}
    )
    def post(self, token, uidb64):
        parsed_body = parse_request_body(request, ['password'])
        validate_required_fields(parsed_body)

        auth_service = AuthService(config)
        access_token, expiry, person_obj = auth_service.reset_user_password(token, uidb64, parsed_body.get('password'))
        return get_success_response(
            message="Your password has been updated!", 
            access_token=access_token, 
            expiry=expiry,
            person=person_obj.as_dict()
        )


@auth_api.route('/<string:provider>/exchange')
class OAuthExchange(Resource):
    def post(self, provider):
        """
        Exchange OAuth authorization code for access token and user info
        
        Args:
            provider: OAuth provider (google, microsoft)
        """
        parsed_body = parse_request_body(
            request,
            ['code', 'redirect_uri', 'code_verifier']
        )
        validate_required_fields(parsed_body)

        oauth_client = OAuthClient(config)
        auth_service = AuthService(config)

        try:
            # Token exchange + user info retrieval
            if provider == "google":
                token_response = oauth_client.get_google_token(
                    parsed_body['code'],
                    parsed_body['redirect_uri'],
                    parsed_body['code_verifier']
                )
                user_info = oauth_client.get_google_user_info(token_response['access_token'])

            elif provider == "microsoft":
                token_response = oauth_client.get_microsoft_token(
                    parsed_body['code'],
                    parsed_body['redirect_uri'],
                    parsed_body['code_verifier']
                )
                user_info = oauth_client.get_microsoft_user_info(token_response['access_token'])

            else:
                return get_failure_response(message=f"Unsupported provider: {provider}")

            # Normalize name + email (same structure for both google and microsoft)
            email = user_info.get('email')
            name = user_info.get('name', '')

            if not email:
                return get_failure_response(message=f"{provider.capitalize()} user info does not contain email.")

            name_parts = name.split(' ', 1)
            first_name, last_name = name_parts[0], name_parts[1] if len(name_parts) > 1 else ""

            # Login or create user
            access_token, expiry, person = auth_service.login_user_by_oauth(
                email, first_name, last_name,
                provider=provider,
                provider_data=user_info
            )

            return get_success_response(person=person.as_dict(), access_token=access_token, expiry=expiry)

        except Exception as e:
            return get_failure_response(message=f"OAuth authentication failed: {str(e)}")


@auth_api.route('/logout')
class Logout(Resource):
    @login_required()
    def post(self, person):
        """
        Logout user - log the event and return success
        
        Args:
            person: Current authenticated user (injected by login_required decorator)
        """
        try:
            # Log the logout attempt
            if person and hasattr(person, 'first_name') and hasattr(person, 'last_name'):
                print(f"User {person.first_name} {person.last_name} (ID: {person.entity_id}) logged out")
            else:
                print("User logged out (person details not available)")
            
            # Note: Frontend will clear local data and redirect
            # JWT tokens will naturally expire based on their expiry time
            
            return get_success_response(message="Logged out successfully")
            
        except Exception as e:
            # Even if there's an error, return success to not block frontend logout
            print(f"Logout endpoint error (non-blocking): {e}")
            return get_success_response(message="Logged out successfully")


@auth_api.route('/2fa/setup')
class TwoFactorSetup(Resource):
    @login_required()
    def post(self, person):
        """
        Initialize 2FA setup - generates QR code and backup codes.
        Does not enable 2FA until verification is complete.

        Args:
            person: Current authenticated user (injected by login_required decorator)
        """
        try:
            person_service = PersonService(config)
            email_service = EmailService(config)

            # Get person's email
            email_obj = email_service.get_email_by_person_id(person.entity_id)
            if not email_obj:
                return get_failure_response(message="User email not found.")

            # Generate TOTP secret
            secret = totp.generate_totp_secret()

            # Generate QR code
            qr_uri = totp.generate_qr_code_uri(secret, email_obj.email)
            qr_image = totp.generate_qr_code_image(qr_uri)

            # Generate backup codes
            backup_codes = totp.generate_backup_codes()

            # Store secret temporarily (not enabled yet)
            person.totp_secret = secret
            person.totp_enabled = False
            person.backup_codes_hash = totp.hash_backup_codes(backup_codes)
            person_service.save_person(person)

            return get_success_response(
                qr_code=f"data:image/png;base64,{qr_image}",
                secret=secret,
                backup_codes=backup_codes,
                message="2FA setup initiated. Please verify with a code to enable."
            )

        except Exception as e:
            return get_failure_response(message=f"Failed to setup 2FA: {str(e)}")


@auth_api.route('/2fa/verify')
class TwoFactorVerify(Resource):
    @login_required()
    def post(self, person):
        """
        Verify TOTP code to enable 2FA.

        Args:
            person: Current authenticated user (injected by login_required decorator)
        """
        try:
            parsed_body = parse_request_body(request, ['totp_code'])
            validate_required_fields(parsed_body)

            person_service = PersonService(config)

            # Refresh person from database
            person = person_service.get_person_by_id(person.entity_id)

            if not person.totp_secret:
                return get_failure_response(message="No 2FA setup found. Please initiate setup first.")

            # Verify the code
            if not totp.verify_totp_code(person.totp_secret, parsed_body['totp_code']):
                return get_failure_response(message="Invalid TOTP code. Please try again.")

            # Enable 2FA
            person.totp_enabled = True
            person_service.save_person(person)

            return get_success_response(message="2FA enabled successfully!")

        except Exception as e:
            return get_failure_response(message=f"Failed to verify 2FA: {str(e)}")


@auth_api.route('/2fa/disable')
class TwoFactorDisable(Resource):
    @login_required()
    def post(self, person):
        """
        Disable 2FA with password confirmation.

        Args:
            person: Current authenticated user (injected by login_required decorator)
        """
        try:
            parsed_body = parse_request_body(request, ['password'])
            validate_required_fields(parsed_body)

            person_service = PersonService(config)
            email_service = EmailService(config)
            login_method_service = LoginMethodService(config)

            # Get email and login method to verify password
            email_obj = email_service.get_email_by_person_id(person.entity_id)
            if not email_obj:
                return get_failure_response(message="User email not found.")

            login_method = login_method_service.get_login_method_by_email_id(email_obj.entity_id)
            if not login_method or not login_method.password:
                return get_failure_response(message="Cannot disable 2FA for this account type.")

            # Verify password
            if not check_password_hash(login_method.password, parsed_body['password']):
                return get_failure_response(message="Incorrect password.")

            # Refresh person from database
            person = person_service.get_person_by_id(person.entity_id)

            # Disable 2FA
            person.totp_secret = None
            person.totp_enabled = False
            person.backup_codes_hash = None
            person_service.save_person(person)

            return get_success_response(message="2FA disabled successfully.")

        except Exception as e:
            return get_failure_response(message=f"Failed to disable 2FA: {str(e)}")


@auth_api.route('/2fa/regenerate-backup-codes')
class TwoFactorRegenerateBackupCodes(Resource):
    @login_required()
    def post(self, person):
        """
        Regenerate backup codes with password confirmation.

        Args:
            person: Current authenticated user (injected by login_required decorator)
        """
        try:
            parsed_body = parse_request_body(request, ['password'])
            validate_required_fields(parsed_body)

            person_service = PersonService(config)
            email_service = EmailService(config)
            login_method_service = LoginMethodService(config)

            # Refresh person from database
            person = person_service.get_person_by_id(person.entity_id)

            if not person.totp_enabled:
                return get_failure_response(message="2FA is not enabled.")

            # Get email and login method to verify password
            email_obj = email_service.get_email_by_person_id(person.entity_id)
            if not email_obj:
                return get_failure_response(message="User email not found.")

            login_method = login_method_service.get_login_method_by_email_id(email_obj.entity_id)
            if not login_method or not login_method.password:
                return get_failure_response(message="Cannot regenerate backup codes for this account type.")

            # Verify password
            if not check_password_hash(login_method.password, parsed_body['password']):
                return get_failure_response(message="Incorrect password.")

            # Generate new backup codes
            backup_codes = totp.generate_backup_codes()
            person.backup_codes_hash = totp.hash_backup_codes(backup_codes)
            person_service.save_person(person)

            return get_success_response(
                backup_codes=backup_codes,
                message="Backup codes regenerated successfully."
            )

        except Exception as e:
            return get_failure_response(message=f"Failed to regenerate backup codes: {str(e)}")


@auth_api.route('/2fa/status')
class TwoFactorStatus(Resource):
    @login_required()
    def get(self, person):
        """
        Get 2FA status for the current user.

        Args:
            person: Current authenticated user (injected by login_required decorator)
        """
        try:
            person_service = PersonService(config)

            # Refresh person from database
            person = person_service.get_person_by_id(person.entity_id)

            return get_success_response(
                is_enabled=person.has_2fa_enabled,
                has_backup_codes=person.has_backup_codes
            )

        except Exception as e:
            return get_failure_response(message=f"Failed to get 2FA status: {str(e)}")

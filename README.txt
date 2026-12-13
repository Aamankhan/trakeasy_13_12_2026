TRAKEASY PREMIUM V4
Run from this folder: python backend/server.py
Open http://127.0.0.1:8080/ (not VS Code Live Preview for form submission).
No Python packages required. Python 3.10+.
Single Submit stores enquiry in backend/private/enquiries.sqlite3 and attempts both notifications.
Confirmation means enquiry saved, not guaranteed message delivery. Provider accepted means queued/accepted by provider, not delivered.
Configure backend/.env from backend/.env.example. Keep it private; never host backend files on public static server.
SMTP: use your authorized mailbox SMTP host, credentials, sender address and recipient.
WhatsApp: configure your approved Meta WhatsApp Business sender, graph version, token, phone-number ID, authorized opted-in recipient (different from sender), approved template and language.
Template body must have five positional parameters in order: reference, name, email, phone, requirements. Suggested body: New website enquiry. Reference: {{1}}. Name: {{2}}. Email: {{3}}. Phone: {{4}}. Requirements: {{5}}. Requirements are shortened to 1000 characters in WhatsApp; email and DB carry full text.
Without credentials notifications are not confirmed; enquiry remains saved in SQLite. Do not assume delivery. Use internal authorized access to inspect email and whatsapp status before any manual resend; no automatic retry to avoid duplicates.
For production deploy behind HTTPS reverse proxy, set SITE_ORIGIN, protect private directory, back up database, establish retention policy, and enable appropriate public abuse protections at edge. Do not use Python development server directly exposed to internet.
Original product photo included; enhanced image is digitally retouched.

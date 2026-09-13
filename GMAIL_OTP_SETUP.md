# Gmail OTP Setup

Forgot-password OTPs are sent through Gmail when these environment variables are set before starting Django:

Create a file named `.env` in the project root:

```text
GMAIL_ADDRESS=your-gmail-address@gmail.com
GMAIL_APP_PASSWORD=your-16-character-gmail-app-password
```

Then start Django:

```powershell
python manage.py runserver 127.0.0.1:8006
```

Use a Gmail app password, not your normal Gmail password. If these values are not set, Django prints OTP emails in the server console for local testing.

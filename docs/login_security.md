# Sign-in security

`POST /auth/login` allows 10 failed attempts for the same client and email in 15 minutes. The next attempt is refused until the window passes. A correct password does not count as a failure.

Admins, teachers and instructors can turn on an authenticator code from Profile → Authenticator. The secret is shown once and stored on the user row after a code confirms it. Students cannot enable it. Sign-in then asks for the 6-digit code before a session is created. Codes from the previous and next 30-second step are accepted.

The limit lives in the application process. Restarting the process clears it.

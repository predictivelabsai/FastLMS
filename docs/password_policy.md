# Password policy

FastLearn rejects new passwords shorter than **12 characters**.

The rule is enforced when:

- a person creates an account at `/auth/register`;
- a person accepts an invitation and sets a password;
- a person resets a password from the email link;
- a signed-in person changes a password on **Profile**.

The register, invitation and reset forms also set the browser `minlength` to 12, and the server checks the length again. Existing passwords are not expired by this change. The next password change must meet the new minimum.

Sign-in attempts on the local-account store are rate-limited. This document does not claim a completed TLS review; confirm TLS 1.2/1.3 for `https://fastlearn.school` with an SSL Labs report before answering that part of the tender.


import resend

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from django.core.exceptions import ImproperlyConfigured


class ResendEmailBackend(BaseEmailBackend):

    def send_messages(self, email_messages):

        if not email_messages:
            return 0

        api_key = getattr(settings, "RESEND_API_KEY", None)

        if not api_key:
            raise ImproperlyConfigured(
                "RESEND_API_KEY is missing from environment variables."
            )

        resend.api_key = api_key

        sent_count = 0

        for message in email_messages:

            if not message.recipients():
                continue

            params = {
                "from": message.from_email or settings.DEFAULT_FROM_EMAIL,
                "to": message.to,
                "subject": message.subject,
                "text": message.body,
            }

            if message.cc:
                params["cc"] = message.cc

            if message.bcc:
                params["bcc"] = message.bcc

            if message.reply_to:
                params["reply_to"] = message.reply_to

            for content, mimetype in getattr(message, "alternatives", []):
                if mimetype == "text/html":
                    params["html"] = content
                    break

            try:
                resend.Emails.send(params)
                sent_count += 1

            except Exception:
                if not self.fail_silently:
                    raise

        return sent_count

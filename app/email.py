import logging
import smtplib
from email.message import EmailMessage

from app.config import settings
from app.models import Booking, Salon

logger = logging.getLogger(__name__)


def send_booking_confirmation_email(booking: Booking, salon: Salon) -> None:
    if not settings.smtp_host:
        logger.warning("SMTP not configured, skipping booking confirmation email")
        return

    services_lines = "\n".join(
        f"  - {item['name']} ({item['duration_minutes']} min, ${item['price']:.2f})"
        for item in booking.services_snapshot
    )

    body = (
        f"Hi {booking.customer_name},\n\n"
        f"Your booking at {salon.name} is confirmed.\n\n"
        f"Reference: {booking.reference}\n"
        f"Date: {booking.date}\n"
        f"Time: {booking.start_time.strftime('%H:%M')} - {booking.end_time.strftime('%H:%M')}\n"
        f"Address: {salon.address}\n\n"
        f"Services:\n{services_lines}\n\n"
        f"See you soon!\n"
    )

    message = EmailMessage()
    message["Subject"] = f"Booking confirmed - {salon.name} ({booking.reference})"
    message["From"] = settings.smtp_from_email
    message["To"] = booking.customer_email
    message.set_content(body)

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(message)
    except Exception:
        logger.exception(
            "Failed to send booking confirmation email: reference=%s, to=%s",
            booking.reference,
            booking.customer_email,
        )

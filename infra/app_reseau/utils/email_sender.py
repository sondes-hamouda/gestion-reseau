import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

SMTP_SERVER = "smtp.gmail.com"   # Serveur SMTP
SMTP_PORT = 587                  # Port TLS
EMAIL_ADDRESS = "ton_email@gmail.com"
EMAIL_PASSWORD = "ton_mot_de_passe_application"  # Mot de passe d'application (Gmail)

def send_email(to_email: str, subject: str, message: str):
    try:
        msg = MIMEMultipart()
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = to_email
        msg["Subject"] = subject

        msg.attach(MIMEText(message, "plain"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.sendmail(EMAIL_ADDRESS, to_email, msg.as_string())

        print(f"📧 Email envoyé à {to_email}")
    except Exception as e:
        print(f"❌ Erreur envoi email: {e}")

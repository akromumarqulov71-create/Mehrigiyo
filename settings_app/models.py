from django.db import models


class SystemSettings(models.Model):
    currency = models.CharField(max_length=10, default="UZS")
    language = models.CharField(max_length=10, default="uz")
    date_format = models.CharField(max_length=20, default="%d.%m.%Y")
    clinic_name = models.CharField(max_length=200, default="Mehrigiyo Denov")
    clinic_phone = models.CharField(max_length=20, default="")
    clinic_address = models.TextField(default="")
    working_hours = models.CharField(max_length=50, default="08:00 - 18:00")
    dark_mode = models.BooleanField(default=False)
    receipt_design = models.CharField(max_length=50, default="standard")
    printer_name = models.CharField(max_length=200, default="")
    smtp_server = models.CharField(max_length=200, default="smtp.gmail.com")
    smtp_port = models.IntegerField(default=587)
    smtp_username = models.CharField(max_length=200, default="")
    smtp_password = models.CharField(max_length=200, default="")
    sms_provider = models.CharField(max_length=50, default="")
    sms_api_key = models.CharField(max_length=200, default="")
    telegram_bot_token = models.CharField(max_length=200, default="")
    backup_time = models.CharField(max_length=5, default="02:00")
    updated_at = models.DateTimeField(auto_now=True)

    def to_dict(self, sensitive=False):
        return {
            "id": self.id,
            "currency": self.currency,
            "language": self.language,
            "date_format": self.date_format,
            "clinic_name": self.clinic_name,
            "clinic_phone": self.clinic_phone,
            "clinic_address": self.clinic_address,
            "working_hours": self.working_hours,
            "dark_mode": self.dark_mode,
            "receipt_design": self.receipt_design,
            "printer_name": self.printer_name,
            "smtp_server": self.smtp_server,
            "smtp_port": self.smtp_port,
            "smtp_username": self.smtp_username,
            "smtp_password": self.smtp_password if sensitive else ("***" if self.smtp_password else ""),
            "sms_provider": self.sms_provider,
            "sms_api_key": self.sms_api_key if sensitive else ("***" if self.sms_api_key else ""),
            "telegram_bot_token": self.telegram_bot_token if sensitive else ("***" if self.telegram_bot_token else ""),
            "backup_time": self.backup_time,
        }


class Branding(models.Model):
    clinic_name = models.CharField(max_length=200, default="Mehrigiyo Denov")
    logo = models.CharField(max_length=256, default="")
    phone = models.CharField(max_length=20, default="")
    telegram = models.CharField(max_length=100, default="")
    instagram = models.CharField(max_length=100, default="")
    facebook = models.CharField(max_length=100, default="")
    address = models.TextField(default="")
    working_hours = models.CharField(max_length=50, default="08:00 - 18:00")
    footer_text = models.TextField(default="")
    updated_at = models.DateTimeField(auto_now=True)

    def to_dict(self):
        return {
            "id": self.id,
            "clinic_name": self.clinic_name,
            "logo": self.logo,
            "phone": self.phone,
            "telegram": self.telegram,
            "instagram": self.instagram,
            "facebook": self.facebook,
            "address": self.address,
            "working_hours": self.working_hours,
            "footer_text": self.footer_text,
        }

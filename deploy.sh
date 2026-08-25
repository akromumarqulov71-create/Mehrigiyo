#!/bin/bash
# Mehrigiyo Django — Server deploy skripti
# Ishlatish: chmod +x deploy.sh && sudo ./deploy.sh

set -e

echo "=== Mehrigiyo Django — Server Deploy ==="

# 1. Python va pip tekshirish
if ! command -v python3 &> /dev/null; then
    echo "Python3 topilmadi, o'rnatilmoqda..."
    apt update && apt install -y python3 python3-pip python3-venv
fi

# 2. Papka yaratish
APP_DIR="/opt/mehrigiyo"
echo "Papka tayyorlanmoqda: $APP_DIR"
mkdir -p $APP_DIR
cp -r . $APP_DIR/
cd $APP_DIR

# 3. Virtual environment
echo "Virtual environment yaratilmoqda..."
python3 -m venv venv
source venv/bin/activate

# 4. Kutubxonalar
echo "Kutubxonalar o'rnatilmoqda..."
pip install --upgrade pip
pip install -r requirements.txt

# 5. .env fayl
if [ ! -f .env ]; then
    SECRET=$(python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
    cat > .env <<EOF
DJANGO_SECRET_KEY=$SECRET
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=*
EOF
    echo ".env fayl yaratildi — DJANGO_ALLOWED_HOSTS ni o'zgartiring!"
fi

# 6. Database migrate
echo "Database migrate..."
python manage.py migrate --noinput

# 7. Static files
echo "Static files yig'ilmoqda..."
python manage.py collectstatic --noinput

# 8. Superuser
echo ""
echo "Admin yaratish uchun quyidagini kiriting:"
echo "Username: ega | Password: ega123"
python manage.py createsuperuser --noinput 2>/dev/null || true

# 9. Systemd service
echo "Systemd service yaratilmoqda..."
cat > /etc/systemd/system/mehrigiyo.service <<EOF
[Unit]
Description=Mehrigiyo Django Server
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=$APP_DIR
ExecStart=$APP_DIR/venv/bin/gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4 --timeout 120
Restart=always

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable mehigiyo
systemctl start mehigiyo

echo ""
echo "=== TAYYOR ==="
echo "Server: http://$(hostname -I | awk '{print $1}'):8000"
echo "Login: ega / ega123"
echo "Boshqarish:"
echo "  systemctl status mehigiyo    — holat"
echo "  systemctl restart mehigiyo   — qayta ishga tushirish"
echo "  journalctl -u mehigiyo -f    — loglar"

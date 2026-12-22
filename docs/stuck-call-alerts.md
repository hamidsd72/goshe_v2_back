# هشدار ساعتی تماس‌های بلاتکلیف

فرمان `check_stuck_calls` تماس‌های حداقل یک‌ساعته با وضعیت شامل «در حال تماس» و
`call_amount IS NULL` را می‌شمارد. برای تعداد مثبت، در هر اجرا به هر شماره
یک پیامک با پترن ثابت `626403` و تنها آرگومان `{0}` (تعداد) می‌فرستد.
این شمارش به کد ۱ محدود نیست. پترن باید در ملی پیامک فعال باشد.
وضعیت تماس و کیف پول تغییر نمی‌کنند. این فرمان به صف رزرو وابسته نیست.

در فایل محیطی بک‌اند، شماره‌ها را با کاما جدا کنید. توکن موجود ملی پیامک استفاده می‌شود.

```dotenv
CALL_ALERT_ADMIN_PHONE=09XXXXXXXXX,09YYYYYYYYY
```

پس از انتشار، ابتدا بدون ارسال پیامک تعداد را بررسی کنید.
این حالت اعتبار پترن و شماره‌ها را بررسی نمی‌کند.

```bash
cd /root/myprojectdir/backend
/root/myprojectdir/myprojectenv/bin/python manage.py check_stuck_calls --dry-run
```

برای اجرای خودکار در اوبونتو فقط یک بار فایل اختصاصی Cron را نصب کنید.
اگر قبلاً فرمان را در crontab گذاشته‌اید، فقط یک زمان‌بندی را نگه دارید.

```bash
sudo tee /etc/cron.d/goshe-call-alert >/dev/null <<'CRON'
0 * * * * root cd /root/myprojectdir/backend && /usr/bin/flock -n /run/goshe-call-alert.lock /root/myprojectdir/myprojectenv/bin/python manage.py check_stuck_calls >> /var/log/goshe-call-alert.log 2>&1
CRON
sudo chmod 644 /etc/cron.d/goshe-call-alert
sudo systemctl enable --now cron
sudo systemctl is-active cron
```

پس از اولین اجرای رأس ساعت سرور، نتیجه را بررسی کنید.

```bash
sudo tail -n 30 /var/log/goshe-call-alert.log
```

`stuck_calls` تعداد تماس‌ها، `accepted` تعداد پیامک‌های دارای رسید سرویس و
`failed` تعداد ارسال‌های تأییدنشده است. اگر فهرست شماره‌ها خالی باشد فرمان خطا
می‌دهد. در صورت خطای ارسال، بقیه شماره‌ها بررسی می‌شوند و فرمان با خطا پایان می‌یابد.

# البيت السوري - نظام الدفع الإلكتروني

## التشغيل
    pip install -r requirements.txt
    python app.py
افتح http://127.0.0.1:5000 . كلمة المرور بتظهر في الشاشة السوداء أول تشغيل بس.
(أو حدّدها قبل أول تشغيل بمتغير ADMIN_PASSWORD)

## الحسابات
المالك: اسم المستخدم admin ونفس كلمة المرور القديمة. حسابات الكاشير والدليفري من تبويب "المستخدمين".
ارفع QR كل محفظة من "أرقام التحويل". اضغط 🔔 على كل جهاز واسمح بالإشعارات
(بتحتاج HTTPS أو localhost، وبتوصل طول ما الموقع مفتوح).

## قاعدة البيانات
sqlite3 في database/storage/albait.db وبتتعمل لوحدها.
على السيرفر خليها على القرص الإضافي: DB_PATH=/path/to/disk/albait.db

## على الإنترنت
شغّله خلف HTTPS مع HTTPS=1 وبسيرفر زي gunicorn:  pip install gunicorn && gunicorn -w 1 app:app

## نسخة احتياطية
    sqlite3 database/storage/albait.db ".backup backup.db"

## طلبات العملاء
اطبع QR صفحة الطلب من تبويب "الطلبات" (لازم الموقع على الإنترنت؛ لو الرابط غلط حدّد PUBLIC_URL).
الأدمن بيعمل حساب لكل كاشير ودليفري من "إدارة الحسابات".
بعد التحديث شغّل: pip install -r requirements.txt
لو الموقع ورا nginx أو استضافة وسيطة شغّله بـ TRUST_PROXY=1.

## تقسيم المشروع
- app.py: التشغيل، config.py: الإعدادات
- database/: الاتصال، schema.sql، الترقيات، البيانات الأولية، وملف القاعدة في storage/
- routes/: ملف لكل قسم. core/: الصلاحيات. services/: الحدود والإشعارات والصور
- templates/ و static/css و static/js: الواجهة
- tests/smoke.py: اختبار سريع (python tests/smoke.py)

لإضافة قسم جديد: اعمل ملف في routes/ فيه Blueprint وضيفه في routes/__init__.py.
لو عندك قاعدة قديمة في data/ بتتنسخ لوحدها أول تشغيل.

## التشغيل والحماية
pip install -r requirements.txt ثم python app.py (بيشتغل بسيرفر waitress).
متأكدش أي دفع غير لما تشوف الفلوس في تطبيق المحفظة: فحص الصور بيمنع التكرار بس ومش بيكشف كل التزوير.
اختبار الضغط tests/load.py على نسخة تجريبية فقط.

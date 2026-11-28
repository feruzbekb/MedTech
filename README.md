<div align="center">

# 🏥 MedClinic — Xususiy Klinikalar Uchun Raqamli Ekotizim (Mini App)

**Bemorlar uchun yagona raqamli tibbiy kabinet: onlayn navbat, dori nazorati, elektron kasallik tarixi, laboratoriya tahlillari va tezkor to‘lovlar tizimi.**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-3.4-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![SQLite](https://img.shields.io/badge/SQLite-ORM-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org)
[![uv](https://img.shields.io/badge/Package_Manager-uv-DE5FE9?style=for-the-badge)](https://github.com/astral-sh/uv)

</div>

---

## 📌 Loyiha Haqida

**MedClinic** — xususiy tibbiyot markazlari va klinikalarda bemorlarga xizmat ko‘rsatish sifatini avtomatlashtirish hamda bemor-shifokor o‘rtasidagi raqamli aloqani soddalashtirish uchun yaratilgan **Standalone Mini App** platformasi.

Ilova brauzerning ortiqcha panellarisiz, mustaqil mobil/desktop oyna (`Standalone App Mode`) ko‘rinishida ishga tushadi va kelajakda **Android / iOS** mobil ilovalariga to‘g‘ridan-to‘g‘ri integratsiya qilish uchun tayyor arxitekturaga ega.

### ✨ Asosiy Imkoniyatlar
* **🔐 Xavfsiz Autentifikatsiya:** Telefon raqam va SHA-256 shifrlangan parol orqali kirish, har bir bemor uchun izolyatsiyalangan shaxsiy kabinet.
* **📅 Aqlli Navbat Tizimi:** Shifokor mutaxassisligi, narxi va qabul vaqtini tanlash; o‘zi yoki oila a'zolari nomidan navbat olish.
* **💊 Interaktiv Dori Nazorati:** Kunlik ichiladigan dorilar jadvali (doza, mahal, muddat) va *"Ichildi"* statusini real vaqtda belgilash.
* **🧪 Tahlil va Kasallik Tarixi:** Laboratoriya natijalarini klinik me'yor (`Normal Range`) bilan avtomatik solishtirish va og‘ishlarni rangli indikatsiya qilish.
* **💳 Avtomatlashtirilgan Hisob-kitob:** Har bir yozilgan qabul uchun avtomatik invoys shakllantirish va Payme / Click / Uzum orqali to‘lov qilish.
* **👨‍👩‍👦 Oila Profili va Telemeditsina:** Bitta akkauntda butun oila a'zolarini boshqarish hamda shifokor bilan onlayn chat.

---

## 🏗 Tizim Arxitekturasi va Foydalanuvchi Oqimi (End-to-End Flow)

Quyidagi sxemada foydalanuvchining ilovaga kirishidan boshlab barcha modullar bilan o‘zaro ta'sir qilish jarayoni tasvirlangan:

```mermaid
flowchart TD
    Start([🚀 Ilovani ishga tushirish: uv run run_app.py]) --> AuthCheck{Sessiya mavjudmi?}
    
    AuthCheck -- Yo'q --> Login[🔑 Kirish sahifasi /login]
    Login -- Akkaunt yo'q --> Register[📝 Ro'yxatdan o'tish /register]
    Register --> SeedData[(🗄️ Bemor profili + Demo tibbiy baza yaratiladi)]
    SeedData --> Dashboard
    Login -- Muvaffaqiyatli --> Dashboard
    
    AuthCheck -- Ha --> Dashboard[🏠 Bosh Sahifa / Dashboard]
    
    Dashboard --> Sidebar[☰ Yon Menyu Navigatsiyasi]
    
    subgraph Core [1. ASOSIY TIBBIY MODULLAR]
        Sidebar --> App[📅 Navbatga yozilish]
        Sidebar --> Meds[💊 Ichiladigan dorilar]
        Sidebar --> Hist[📋 Kasallik tarixi]
        Sidebar --> Labs[🧪 Tahlil natijalari]
    end
    
    subgraph Clinic [2. KLINIKA KATALOGI]
        Sidebar --> Docs[👨‍⚕️ Shifokorlar]
        Sidebar --> Serv[🏷️ Xizmatlar va narxlar]
    end
    
    subgraph FinanceProfile [3. MOLIYA, ALOQA VA PROFIL]
        Sidebar --> Pay[💳 To'lovlar]
        Sidebar --> Chat[💬 Onlayn chat]
        Sidebar --> Fam[👨‍👩‍👦 Oila a'zolari]
        Sidebar --> Set[⚙️ Tibbiy karta]
    end
    
    App -. Avtomatik invoys yaratadi .-> Pay
    Docs -. Shifokorni tanlab o'tish .-> App
    Fam -. Bemor sifatida tanlash .-> App
```

---

## 🔄 Modullar Bo‘yicha Kirish va Chiqish Spetsifikatsiyasi (I/O)

Har bir bo‘limning texnik ishlash mantig‘i — foydalanuvchi tizimga nima kiritishi (**Input**), backendda qanday jarayon bajarilishi (**Process**) va ekranda qanday natija qaytarilishi (**Output**):

| # | Modul / Sahifa | Endpoint | Kirish Ma'lumotlari (Input) | Backend Jarayoni (Process) | Chiqish Natijasi (Output) |
| :-: | :--- | :--- | :--- | :--- | :--- |
| **0** | **Autentifikatsiya** | `POST /register`<br>`POST /login` | `full_name`, `phone`, `password` | Parolni SHA-256 xeshlash, DB da tekshirish, yangi userga demo tibbiy karta biriktirish va Cookie sessiya ochish. | Himoyalangan Bosh sahifaga (`/`) yo‘naltirish yoki xatolik xabari. |
| **1** | **Bosh sahifa** | `GET /` | Joriy foydalanuvchi sessiyasi (`user_id`) | Foydalanuvchining faol navbatlari, dorilari, tashriflari va tahlillar sonini agregatsiya qilish. | 4 ta KPI statistika kartasi va bugungi dorilarning tezkor ro‘yxati. |
| **2** | **Navbatga yozilish** | `POST /appointments/add`<br>`POST /appointments/delete/{id}` | `patient_name`, `doctor_id`, `appointment_date`, `appointment_time` | Qabulni `appointments` jadvaliga saqlash va `payments` jadvalida avtomatik to‘lanmagan chek yaratish. | Tasdiqlangan navbatlar kartochkasi (shifokor, bemor, vaqt, narx) va bekor qilish tugmasi. |
| **3** | **Ichiladigan dorilar** | `POST /medications/toggle/{id}` | Dori ID raqami (`med_id`) | `taken_today` qiymatini teskarisiga (`True/False`) o‘zgartirish va yon menyu badge hisoblagichini yangilash. | Dori dozasi, ichish mahali, muddati va interaktiv *"Ichildi / Ichish kerak"* tugmasi. |
| **4** | **Kasallik tarixi** | `GET /history` | Sessiya `user_id` | Bemorning barcha tashriflarini sana bo‘yicha teskari tartibda (`DESC`) saralab olish. | Tashrif sanasi, klinik tashxis, shifokor F.I.Sh. va batafsil tavsiyalar arxivi. |
| **5** | **Tahlil natijalari** | `GET /labs` | Sessiya `user_id` | Tahlil qiymatini `normal_range` (me'yor) bilan solishtirish va `is_normal` flagini tekshirish. | Tahlillar jadvali; me'yordan og‘ishlar avtomatik **qizil rangda** ajratiladi. |
| **6** | **Shifokorlar** | `GET /doctors` | Tanlangan shifokor ID (`?doctor_id=`) | Klinika mutaxassislari ro‘yxatini reyting, xona va qabul narxi bilan yuklash. | Shifokorlar katalogi va to‘g‘ridan-to‘g‘ri qabulga yozilish tugmasi. |
| **7** | **Xizmatlar va narxlar** | `GET /services` | Sahifaga so‘rov | Diagnostika va laboratoriya prays-listini kategoriyalar bo‘yicha olish. | Xizmat nomi, kategoriyasi, tayyor bo‘lish vaqti va aniq narxi. |
| **8** | **To‘lovlar** | `POST /payments/pay/{id}` | `payment_id`, to‘lov tizimi (`Payme`, `Click`, `Uzum`) | Invoys statusini `"To'langan"` ga o‘tkazish va umumiy qarzdorlikni qayta hisoblash. | Jami qarzdorlik ko‘rsatkichi, to‘lovlar tarixi va elektron chek statusi. |
| **9** | **Onlayn chat** | `POST /chat/send` | Xabar matni (`text`) | Xabarni vaqt belgisi bilan bazaga yozish va navbatchi shifokor javobini generatsiya qilish. | Ikki tomonlama real-vaqt ko‘rinishidagi telemeditsina muloqot oynasi. |
| **10** | **Oila a'zolari** | `POST /family/add` | `full_name`, `relation`, `birth_date`, `blood_type` | Qarindosh profilini asosiy foydalanuvchi akkauntiga bog‘lash. | Oila a'zolari ro‘yxati va ular nomidan navbat olish imkoniyati. |
| **11** | **Tibbiy karta** | `POST /settings/update` | `full_name`, `birth_date`, `blood_type`, `allergies` | Foydalanuvchining shaxsiy tibbiy ma'lumotlarini yangilash. | Yangilangan profil va yon menyuda doimiy ko‘rinuvchi qon guruhi indikatori. |

---

## 🗄 Ma'lumotlar Bazasi Sxemasi (Database Models)

Tizim SQLAlchemy ORM orqali boshqariladigan **10 ta o‘zaro bog‘langan jadval** asosida ishlaydi:

```text
User (Bemorlar)
 ├──< Appointment (Navbatlar)
 ├──< Medication (Ichiladigan dorilar)
 ├──< MedicalHistory (Kasallik tarixi)
 ├──< LabResult (Laboratoriya natijalari)
 ├──< Payment (To'lovlar va cheklar)
 ├──< ChatMessage (Onlayn chat xabarlari)
 └──< FamilyMember (Oila a'zolari)

Doctor (Klinika shifokorlari katalogi)
ServiceItem (Klinika xizmatlari prays-listi)
```

---

## 📂 Loyiha Tuzilmasi

```text
MedTech/
├── app/
│   ├── static/
│   │   └── manifest.json        # PWA va Standalone oyna konfiguratsiyasi
│   ├── templates/
│   │   ├── base.html            # Yig'iladigan yon menyu (Sidebar) va asosiy karkas
│   │   ├── login.html           # Tizimga kirish interfeysi
│   │   ├── register.html        # Ro'yxatdan o'tish interfeysi
│   │   ├── index.html           # Bosh sahifa (KPI kartalar va tezkor jadval)
│   │   ├── appointments.html    # Navbatga yozilish va boshqarish
│   │   ├── medications.html     # Dorilar jadvali va nazorati
│   │   ├── history.html         # Kasallik tarixi arxivi
│   │   ├── labs.html            # Laboratoriya tahlillari
│   │   ├── doctors.html         # Shifokorlar katalogi
│   │   ├── services.html        # Xizmatlar va narxlar
│   │   ├── payments.html        # Moliya va onlayn to'lovlar
│   │   ├── chat.html            # Telemeditsina chat
│   │   ├── family.html          # Oila a'zolari boshqaruvi
│   │   └── settings.html        # Shaxsiy tibbiy karta
│   ├── __init__.py
│   ├── database.py              # SQLite ulanish va sessiya generatori
│   ├── models.py                # SQLAlchemy ma'lumotlar modellari
│   └── main.py                  # FastAPI marshrutlar va biznes mantiq
├── klinika.db                   # SQLite ma'lumotlar bazasi (avtomatik yaratiladi)
├── pyproject.toml               # Loyiha bog'liqliklari (Dependencies)
├── run_app.py                   # Mini App Standalone ishga tushirgich
└── README.md                    # Texnik hujjat
```

---

## 🚀 O‘rnatish va Ishga Tushirish

Loyiha **uv** paketlar menejeri yordamida bir necha soniya ichida sozlanadi va ishga tushiriladi.

### 1. Repositoryni klonlash
```bash
git clone [https://github.com/feruzbekb/MedTech.git](https://github.com/feruzbekb/MedTech.git)
cd MedTech
```

### 2. Bog‘liqliklarni o‘rnatish
```bash
uv sync
```

### 3. Mini App rejimida ishga tushirish
```bash
uv run run_app.py
```
> **Eslatma:** Ushbu buyruq FastAPI serverini fonda ishga tushiradi va ilovani avtomatik ravishda brauzer manzil qatorisiz, alohida **Standalone Mini App** oynasida (`http://127.0.0.1:8000`) ochadi.

---

## 🗺 Rivojlantirish Rejasi (Roadmap)

- [x] Bemor shaxsiy kabineti va 11 ta asosiy modul arxitekturasi
- [x] Sessiyaga asoslangan autentifikatsiya (Register / Login / Logout)
- [x] Standalone Mini App oyna rejimi (`manifest.json` + `run_app.py`)
- [ ] **Shifokor va Admin Paneli (`RBAC`):** Shifokorlar uchun bemorga yangi retsept, tashxis va tahlil kiritish interfeysi
- [ ] **PDF Eksport:** Tahlil natijalari va elektron retseptlarni QR-kodli PDF shaklida yuklab olish
- [ ] **Bildirishnomalar:** Dori ichish vaqti kelganda Telegram Bot / Push orqali avtomatik eslatma yuborish
- [ ] **Mobil Ilovalar:** Capacitor / Flutter orqali Android (`.apk`) va iOS (`.ipa`) versiyalarini yig‘ish

---

<div align="center">
  <sub>Ishlab chiquvchi: <b>Feruzbek</b> • MedTech Platformasi © 2026</sub>
</div>
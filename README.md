# 🔐 User Login — Django + React with Google OAuth

A full-stack authentication system built with **Django REST Framework** (backend) and **React + Vite** (frontend), featuring Google OAuth2 login, OTP-based email verification, JWT token management, and secure document upload.

---

## 🚀 Features

- ✅ Google OAuth2 Login (one-click sign-in)
- ✅ OTP-based Email Verification (6-digit OTP via Gmail SMTP)
- ✅ Two-step Signup (Send OTP → Verify OTP → Complete Profile)
- ✅ JWT Access & Refresh Token (via SimpleJWT)
- ✅ Custom User Model (email as USERNAME_FIELD)
- ✅ Forgot Password & Reset Password (UUID token via email)
- ✅ PDF/Document Upload (authenticated, per-user)
- ✅ Profile completion flag (`needs_completion` / `profile_complete`)
- ✅ CORS configured for local + tunnel URLs
- ✅ IST Timezone (`Asia/Kolkata`)

---

## 🗂️ Project Structure

```
Google_Auth/
├── User_Login/                 # Django project
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── accounts/                   # Main Django app
│   ├── models.py               # User, EmailOTP, PasswordResetToken, Document
│   ├── serializers.py          # EmailTokenObtainPairSerializer, DocumentSerializer
│   ├── views.py                # All API views
│   ├── urls.py                 # API routes
│   ├── utils.py                # send_otp_email, send_reset_email
│   ├── admin.py
│   └── migrations/
├── frontend/                   # React + Vite frontend
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Login.jsx           # /login
│   │   │   ├── Signup.jsx          # /signup
│   │   │   ├── VerifyOTP.jsx       # /otp-verify
│   │   │   ├── CompleteSignup.jsx  # /complete-signup
│   │   │   ├── Dashboard.jsx       # /dashboard
│   │   │   ├── ForgotPassword.jsx  # /forgot-password
│   │   │   └── ResetPassword.jsx   # /reset-password
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── media/
│   └── pdfs/                   # Uploaded documents stored here
├── .env                        # Secret keys (never commit this)
├── .gitignore
├── manage.py
└── requirements.txt
```

---

## ⚙️ Setup & Installation

### Prerequisites

- Python 3.12+
- Node.js 18+
- Gmail account (for SMTP)
- Google Cloud OAuth2 credentials

---

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/User_Login.git
cd User_Login
```

---

### 2. Create `.env` File

Create a `.env` file in the project root (next to `manage.py`):

```env
SECRET_KEY=your_django_secret_key

EMAIL_HOST_USER=your_gmail@gmail.com
EMAIL_HOST_PASSWORD=your_gmail_app_password

GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret

FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:8000
```

> ⚠️ Never commit `.env` to GitHub — add it to `.gitignore`

---

### 3. Backend Setup

```bash
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate         # Windows
# source venv/bin/activate    # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Apply migrations
python manage.py migrate

# Run development server
python manage.py runserver
```

Backend runs at: `http://127.0.0.1:8000`

---

### 4. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at: `http://localhost:5173`

---

## 🖥️ Frontend Routes

| Route | Page | Description |
|-------|------|-------------|
| `/` | → `/login` | Redirects to login |
| `/login` | Login.jsx | Email/password or Google login |
| `/signup` | Signup.jsx | Enter email to receive OTP |
| `/otp-verify` | VerifyOTP.jsx | Enter 6-digit OTP |
| `/complete-signup` | CompleteSignup.jsx | Fill profile after OTP verified |
| `/dashboard` | Dashboard.jsx | Protected user dashboard |
| `/forgot-password` | ForgotPassword.jsx | Request password reset email |
| `/reset-password` | ResetPassword.jsx | Reset password via token link |
| `*` | → `/login` | Unknown routes redirect to login |

---

## 📡 API Endpoints

Base URL: `http://127.0.0.1:8000/api/`

### Auth

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `send-otp/` | Send OTP to email for signup | No |
| POST | `verify-otp/` | Verify 6-digit OTP | No |
| POST | `complete-signup/` | Complete profile after OTP verified | No |
| POST | `login/` | Login with email & password → returns JWT | No |
| POST | `refresh/` | Refresh access token | No |
| POST | `forgot-password/` | Send password reset link to email | No |
| POST | `reset-password/` | Reset password using UUID token | No |
| POST | `google-login/` | Google OAuth2 login → returns JWT | No |

### Documents

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `documents/` | List user's uploaded documents | Yes |
| POST | `documents/` | Upload a new document (PDF) | Yes |
| GET | `documents/{id}/` | Retrieve a document | Yes |
| DELETE | `documents/{id}/` | Delete a document | Yes |

---

## 🗃️ Database Models

### `User` (Custom — extends AbstractUser)

| Field | Type | Description |
|-------|------|-------------|
| `email` | EmailField (unique) | Login identifier |
| `username` | CharField | Display name |
| `first_name` | CharField | First name |
| `last_name` | CharField | Last name |
| `phone` | CharField | Phone number |
| `age` | IntegerField | Age |
| `address` | TextField | Address |
| `is_verified` | BooleanField | OTP verified? |
| `profile_complete` | BooleanField | Signup complete? |
| `auth_provider` | CharField | `email` or `google` |

### `EmailOTP`

| Field | Type | Description |
|-------|------|-------------|
| `user` | FK → User | Linked user |
| `email` | EmailField | Target email |
| `otp` | CharField(6) | 6-digit OTP |
| `is_used` | BooleanField | Used/expired? |
| `created_at` | DateTimeField | Created timestamp |

### `PasswordResetToken`

| Field | Type | Description |
|-------|------|-------------|
| `user` | FK → User | Linked user |
| `token` | UUIDField | Unique reset token |
| `is_used` | BooleanField | Used/expired? |
| `created_at` | DateTimeField | Created timestamp |

### `Document`

| Field | Type | Description |
|-------|------|-------------|
| `user` | FK → User | Owner |
| `file` | FileField | Stored at `media/pdfs/` |
| `uploaded_at` | DateTimeField | Upload timestamp |

---

## 🔄 Authentication Flows

### Email Signup Flow

```
POST /send-otp/        → OTP sent to email
        ↓
POST /verify-otp/      → OTP verified, user activated
        ↓
POST /complete-signup/ → Username, password, profile info saved
                       → profile_complete = True
        ↓
Redirect → /dashboard
```

### Google Login Flow

```
User clicks "Login with Google" (@react-oauth/google)
        ↓
Frontend gets access_token from Google
        ↓
POST /google-login/    → Backend calls Google userinfo API
        ↓
get_or_link_user()     → Creates or fetches user
        ↓
Returns JWT tokens + needs_completion flag
        ↓
needs_completion = true  → /complete-signup
needs_completion = false → /dashboard
```

### Password Reset Flow

```
POST /forgot-password/ → UUID token generated, reset link emailed
        ↓
User clicks link → /reset-password?token=<uuid>
        ↓
POST /reset-password/  → Token validated, password updated
        ↓
Redirect → /login
```

---

## 🔑 JWT Token Configuration

| Setting | Value |
|---------|-------|
| Access Token Lifetime | 60 minutes |
| Refresh Token Lifetime | 7 days |
| Rotate Refresh Tokens | Yes |
| Auth Header | `Bearer <token>` |

---

## 🔑 Google OAuth2 Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create project → **APIs & Services** → **Credentials**
3. Create **OAuth 2.0 Client ID** (Web Application)
4. Add Authorized JavaScript Origins:
   ```
   http://localhost:5173
   http://localhost:8000
   ```
5. Copy **Client ID** and **Client Secret** → paste in `.env`

---

## 📧 Gmail SMTP Setup

1. Enable **2-Step Verification** on your Gmail account
2. Go to **Google Account** → **Security** → **App Passwords**
3. Generate an App Password for "Mail"
4. Use that 16-character password as `EMAIL_HOST_PASSWORD` in `.env`

---

## 🛡️ Security Notes

- All secrets stored in `.env` — never hardcoded
- JWT used for all protected endpoints
- Password reset tokens are UUID-based and single-use
- OTPs are single-use and linked to unverified users
- Unverified users auto-deleted on new signup attempt with same email
- `profile_complete` flag controls access to dashboard

---

## 🧰 Tech Stack

### Backend
| Package | Version | Purpose |
|---------|---------|---------|
| Django | 6.0.4 | Web framework |
| djangorestframework | 3.17.1 | REST API |
| djangorestframework-simplejwt | 5.5.1 | JWT authentication |
| google-auth | 2.50.0 | Google OAuth2 |
| django-cors-headers | 4.9.0 | CORS handling |
| python-dotenv | 1.2.2 | Environment variables |
| pillow | 12.2.0 | Image/file handling |
| cryptography | 47.0.0 | Secure encryption |

### Frontend
| Package | Version | Purpose |
|---------|---------|---------|
| react | 18.2.0 | UI framework |
| react-dom | 18.2.0 | DOM rendering |
| react-router-dom | 6.30.3 | Client-side routing |
| axios | 1.16.0 | HTTP requests |
| @react-oauth/google | 0.13.5 | Google OAuth button |
| vite | 8.0.12 | Build tool |

---

## 👨‍💻 Author

**Abhishek**  
Built with Django 6.0.4 + React 18 + Vite — May 2026

---

## 📄 License

This project is for educational/personal use. Feel free to fork and modify.

# RemaPomiary API (Backend)

Asynchroniczne REST API w języku Python służące do obsługi strony internetowej i portalu sprzedaży oraz zarządzania **dożywotnimi licencjami** dla aplikacji mobilnej **RemaPomiary** (na tablet Android, dla elektryków i osób wykonujących pomiary).

---

## Baza danych

- **Silnik bazy danych:** **PostgreSQL** (w testach automatycznych wspierany również `aiosqlite`).
- **Komunikacja z bazą:** asynchroniczne sesje **SQLAlchemy 2.x (`AsyncSession`)** przez sterownik **`asyncpg`**.
- **Migracje schematu:** **Alembic** (katalog `alembic/versions/`).
- **Główne tabele:** `users`, `companies`, `licenses`, `license_audit_logs`, `licenses_products`, `orders`, `order_items`, `discount_codes`, `news`, `tickets`, `ticket_messages`, `email_logs`, `refresh_tokens`, `pending_registrations`, `verify_codes`, `password_reset_tokens`.

---

## Wykorzystane biblioteki (`requirements.txt`)

- **`fastapi` (`~=0.165.0`)** — asynchroniczny framework HTTP + automatyczna dokumentacja Swagger / OpenAPI (`/docs`).
- **`sqlalchemy[asyncio]`** — ORM i zapytania bazodanowe w trybie asynchronicznym (SQLAlchemy 2.x).
- **`asyncpg`** / **`psycopg[binary]`** — asynchroniczny i synchroniczny (dla migracji) sterownik PostgreSQL.
- **`alembic`** — bezpieczne migracje struktury bazy danych.
- **`pydantic`**, **`pydantic-settings`**, **`email-validator`** — walidacja danych wejściowych/wyjściowych oraz wczytywanie konfiguracji z `.env`.
- **`pyjwt`** — generowanie i weryfikacja tokenów JWT (`access_token`, `refresh_token`, tokeny rejestracyjne).
- **`fastapi-mail`** — asynchroniczna wysyłka powiadomień e-mail przez SMTP.
- **`python-dotenv`** — obsługa zmiennych środowiskowych z pliku `.env`.
- **`python-multipart`** — obsługa formularza logowania OAuth2 w Swagger UI (`/auth/token`).
- **`pytest`**, **`pytest-asyncio`**, **`httpx`**, **`aiosqlite`** — pakiet asynchronicznych testów jednostkowych i integracyjnych.

---

## Architektura projektu

- `main.py` — konfiguracja aplikacji FastAPI, middleware CORS oraz podpięcie wszystkich routerów.
- `core/` — konfiguracja z `.env` (`config.py`), asynchroniczne połączenie z PostgreSQL (`database.py`), kryptografia haseł `PBKDF2-SHA256`, JWT i generator kluczy licencji (`security.py`).
- `dependencies/` — zależności FastAPI do uwierzytelniania JWT i sprawdzania roli administratora (`get_current_user`, `require_admin`).
- `models/` — modele tabel SQLAlchemy.
- `schemas/` — schematy Pydantic definiujące format żądań i odpowiedzi JSON.
- `repositories/` — warstwa zapytań do bazy danych.
- `services/` — logika biznesowa (rejestracja, logowanie z rotacją tokenów, zamówienia i atomowe przyznawanie licencji, statusy licencji, rabaty, aktualizacje, tickety, odporny serwis e-mail z dziennikiem `email_logs`).
- `routers/` — endpointy HTTP pogrupowane tematycznie.
- `uploads/app/` — docelowy katalog na plik instalacyjny aplikacji (`RemaPomiary.apk`).
- `tests/` — testy automatyczne obejmujące cały cykl życia kont, zamówień, płatności, licencji, rabatów i bezpieczeństwa.

---

## Najważniejsze mechanizmy biznesowe

- **Rejestracja i aktywacja:** dwuetapowa rejestracja (kod 6-cyfrowy oraz link weryfikacyjny z przekierowaniem do Reacta), przypisanie firmy do konta, limit 5 błędnych prób kodu.
- **Uwierzytelnianie JWT:** `access_token` (30 min) + `refresh_token` (30 dni) zapisywany w bazie jako hash SHA-256 z rotacją przy odświeżaniu oraz możliwością wylogowania ze wszystkich sesji (`/auth/logout-all`).
- **Zamówienia i przelew tradycyjny:** złożenie zamówienia tworzy wpis o statusie `pending` (*Oczekuje na płatność*) oraz od razu udostępnia dane do przelewu na stronie i w e-mailu. Administrator potwierdza opłacenie (atomowe wygenerowanie dożywotnich licencji) albo anuluje zamówienie.
- **Licencje i 30-dniowe okno offline:** licencje są dożywotnie (`expiry_date=None`), a jedyne 3 wyliczane statusy to `free` (**Wolna**), `occupied` (**Zajęta**) i `needs_refresh` (**Wymaga odświeżenia** po 30 dniach bez połączenia online).
- **Pobieranie aplikacji APK:** chronione JWT endpointy `GET /app/download/info` oraz `GET /app/download` serwujące plik z `uploads/app/RemaPomiary.apk`.

---

## Uruchomienie i testy (Windows PowerShell)

1. Uzupełnij plik `.env` (dane PostgreSQL `DATABASE_URL`, klucze `JWT_SECRET_KEY`, dane SMTP `MAIL_*` oraz dane do przelewu `BANK_*`).
2. Wykonaj migracje bazy danych:
   ```powershell
   .\.venv\Scripts\alembic.exe upgrade head
   ```
3. Uruchom serwer API:
   ```powershell
   .\.venv\Scripts\uvicorn.exe main:app --reload
   ```
   Dokumentacja Swagger będzie dostępna pod adresem `http://localhost:8000/docs`.
4. Uruchom testy:
   ```powershell
   .\.venv\Scripts\pytest.exe -v
   ```

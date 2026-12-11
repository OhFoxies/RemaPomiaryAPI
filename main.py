from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import models
from core.config import settings
from core.database import engine
from routers import admin_companies as admin_companies_router
from routers import admin_users as admin_users_router
from routers import app_download as app_download_router
from routers import auth as auth_router
from routers import discounts as discounts_router
from routers import licenses as licenses_router
from routers import mails as mails_router
from routers import news as news_router
from routers import orders as orders_router
from routers import products as products_router
from routers import registration as registration_router
from routers import tickets as tickets_router

OPENAPI_TAGS = [
	{"name": "Registration", "description": "Rejestracja użytkowników i firm oraz weryfikacja e-mail (kod/link)."},
	{"name": "Authentication & Profile", "description": "Logowanie JWT, refresh tokeny, wylogowanie, reset/zmiana hasła oraz profil użytkownika i firmy."},
	{"name": "Products", "description": "Publiczne przeglądanie dostępnych pakietów licencyjnych."},
	{"name": "Orders", "description": "Składanie zamówień, podgląd statusów, dane do przelewu i anulowanie."},
	{"name": "Licenses", "description": "Podgląd własnych licencji (Wolna / Zajęta / Wymaga odświeżenia) i przypisanych urządzeń."},
	{"name": "App Download", "description": "Pobieranie pliku instalacyjnego APK aplikacji mobilnej na tablet Android."},
	{"name": "Discounts", "description": "Walidacja kodów rabatowych przed złożeniem zamówienia."},
	{"name": "News", "description": "Publiczny moduł aktualizacji aplikacji mobilnej RemaPomiary."},
	{"name": "Tickets", "description": "Zgłoszenia wsparcia technicznego i wymiana wiadomości z obsługą."},
	{"name": "Admin - Users", "description": "Administracyjne zarządzanie użytkownikami i powiązanymi firmami."},
	{"name": "Admin - Companies", "description": "Administracyjne zarządzanie firmami oraz powiązanymi użytkownikami, licencjami i zamówieniami."},
	{"name": "Admin - Products", "description": "Administracyjne zarządzanie pakietami licencyjnymi."},
	{"name": "Admin - Orders", "description": "Obsługa zamówień, potwierdzanie płatności przelewem oraz anulowanie zamówień."},
	{"name": "Admin - Licenses", "description": "Ręczne nadawanie, odbieranie, edycja, przenoszenie i audyt licencji."},
	{"name": "Admin - Discounts", "description": "Zarządzanie kodami rabatowymi i limitami użyć."},
	{"name": "Admin - News", "description": "Tworzenie, edycja, publikacja i ukrywanie aktualizacji aplikacji."},
	{"name": "Admin - Tickets", "description": "Obsługa zgłoszeń przez administratora."},
	{"name": "Admin - Emails", "description": "Dziennik wysyłki e-maili, ręczna wysyłka i ponawianie błędów SMTP."},
]


@asynccontextmanager
async def lifespan(app: FastAPI):
	yield
	await engine.dispose()


app = FastAPI(
	title="RemaPomiary API",
	description=(
		"Asynchroniczne API do obsługi sprzedaży, płatności przelewem tradycyjnym, "
		"automatycznego i ręcznego zarządzania licencjami, aktualności oraz systemu ticketów "
		"dla aplikacji RemaPomiary."
	),
	version="1.1.0",
	openapi_tags=OPENAPI_TAGS,
	lifespan=lifespan,
)

app.add_middleware(
	CORSMiddleware,
	allow_origins=settings.CORS_ORIGINS,
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)


@app.get("/health", tags=["Health"], summary="Sprawdzenie stanu API")
async def healthcheck():
	return {"status": "ok"}


app.include_router(registration_router.router)
app.include_router(auth_router.router)
app.include_router(admin_users_router.router)
app.include_router(admin_companies_router.router)
app.include_router(products_router.router)
app.include_router(discounts_router.router)
app.include_router(orders_router.router)
app.include_router(licenses_router.router)
app.include_router(app_download_router.router)
app.include_router(news_router.router)
app.include_router(tickets_router.router)
app.include_router(mails_router.router)

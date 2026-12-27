import os
import json
import html
import aiohttp
from aiohttp import web
from datetime import datetime

from aiogram import Bot, Dispatcher, F, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    WebAppInfo,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

# ---------------- SOZLAMALAR ----------------
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ORDERS_GROUP_ID = int(os.getenv("ORDERS_GROUP_ID", "-1004481951922"))
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "barchinoy2027")  # .env ga qo'shib qo'y

# Render.com dagi Django sayting manzili
DJANGO_URL = os.getenv("DJANGO_URL", "https://onrender.com")
# Botning o'zi turgan Render Webhook manzili
BOT_WEBHOOK_URL = os.getenv("BOT_WEBHOOK_URL", "https://onrender.com")
WEBHOOK_PATH = f"/webhook/{TOKEN}"

BOUTIQUE_LAT = 40.76131161416723
BOUTIQUE_LON = 72.35441157515811

if not TOKEN:
    raise SystemExit("BOT_TOKEN o'rnatilmagan!")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


class AdminAuth(StatesGroup):
    waiting_for_password = State()


# ---------------- YORDAMCHI FUNKSIYALAR ----------------
def money(n) -> str:
    return f"{int(n):,}".replace(",", " ")


def get_main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="🛍️ Mahsulotlar katalogi", web_app=WebAppInfo(url=DJANGO_URL))
    builder.button(text="📍 Butik manzili", callback_data="boutique_location")
    builder.button(text="📞 Aloqa / Murojaat", callback_data="contact")
    builder.button(text="ℹ️ Butik haqida", callback_data="about")
    builder.button(text="🔐 Admin Panel", callback_data="admin_login")
    builder.adjust(1, 2, 1, 1)
    return builder.as_markup()


def back_button():
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="back_to_main")
    return builder.as_markup()


async def safe_edit(callback: types.CallbackQuery, text: str, markup=None):
    try:
        await callback.message.edit_text(text, reply_markup=markup)
    except Exception:
        try:
            await callback.message.delete()
        except Exception:
            pass
        await callback.message.answer(text, reply_markup=markup)


# ---------------- KOMANDALAR ----------------
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "✨ <b>Assalomu alaykum!</b> BARCHINOY BOUTIQUE — premium atirlar va brend kiyimlar do‘koniga xush kelibsiz.\n\n"
        "Katalogga kirish uchun <b>«🛍️ Mahsulotlar katalogi»</b> tugmasini bosing 👇",
        reply_markup=get_main_menu(),
    )


@dp.message(Command("id"))
async def cmd_id(message: types.Message):
    await message.answer(f"Chat ID: <code>{message.chat.id}</code>")


# ---------------- ADMIN PANEL PAROL ORQALI KIRISH ----------------
@dp.callback_query(F.data == "admin_login")
async def ask_admin_password(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(AdminAuth.waiting_for_password)
    await callback.message.answer("🔐 <b>Admin panelga kirish uchun maxfiy parolni kiriting:</b>")
    await callback.answer()


@dp.message(AdminAuth.waiting_for_password)
async def check_admin_password(message: types.Message, state: FSMContext):
    entered_pass = message.text.strip() if message.text else ""
    # Xavfsizlik uchun yozilgan parol xabarini darhol o'chiramiz
    try:
        await message.delete()
    except Exception:
        pass

    if entered_pass == ADMIN_PASSWORD:
        await state.clear()
        builder = InlineKeyboardBuilder()
        builder.button(
            text="🛠 Django Admin Panelni ochish",
            web_app=WebAppInfo(url=f"{DJANGO_URL}/admin/"),
        )
        await message.answer(
            "✅ <b>Parol to‘g‘ri!</b>\n\n"
            "Yangi tovar qo‘shish, narx va qoldiqlarni o‘zgartirish uchun pastdagi tugmani bosing 👇",
            reply_markup=builder.as_markup(),
        )
    else:
        await message.answer("❌ <b>Parol noto‘g‘ri!</b> Qaytadan urinib ko‘ring yoki /start bosing.")


# ---------------- MENYU BO'LIMLARI ----------------
@dp.callback_query(F.data == "about")
async def show_about(callback: types.CallbackQuery):
    await safe_edit(
        callback,
        "💎 <b>Bizning Butik haqida:</b>\n\n"
        "💎 BARCHINOY BOUTIQUE - bu sizning shaxsiy uslubingizni va jozibangizni oshirishga yordam beradigan joy. "
        "Biz faqatgina eng sara, eksklyuziv va jahon brendiga ega bo'lgan atir-upalar hamda kiyimlarni taqdim etamiz.",
        back_button(),
    )
    await callback.answer()


@dp.callback_query(F.data == "boutique_location")
async def show_boutique_location(callback: types.CallbackQuery):
    await callback.message.answer(
        "📍 <b>Bizning butik manzili:</b>\n\n"
        "Andijon shahri, MILLIY TIKLANISH ko'chasi 16b uy!\n"
        "Mo'ljal: MAZZA SOMSA yaqinida"
    )
    await callback.message.answer_location(
        latitude=BOUTIQUE_LAT,
        longitude=BOUTIQUE_LON,
        reply_markup=back_button(),
    )
    await callback.answer()


@dp.callback_query(F.data == "contact")
async def show_contact(callback: types.CallbackQuery):
    await safe_edit(
        callback,
        "📞 <b>Biz bilan bog'lanish:</b>\n\n"
        "Savollar bo'yicha menejerga murojaat qiling:\n"
        "Telefon: +998 97 996 89 01",
        back_button(),
    )
    await callback.answer()


@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: types.CallbackQuery):
    await safe_edit(callback, "✨ Asosiy menyudasiz:", get_main_menu())
    await callback.answer()


# ---------------- SOTUVCHILAR GURUHIDA CHEKNI TASDIQLASH ----------------
@dp.callback_query(F.data.startswith("confirm_order_"))
async def confirm_order_handler(callback: types.CallbackQuery):
    order_id = callback.data.split("_")[-1]
    seller_name = f"@{callback.from_user.username}" if callback.from_user.username else callback.from_user.full_name

    # Django backendga so'rov yuborib, ombordagi mahsulot sonini kamaytiramiz
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{DJANGO_URL}/api/orders/{order_id}/confirm/") as resp:
                if resp.status == 200:
                    old_text = callback.message.html_text
                    new_text = f"{old_text}\n\n✅ <b>TASDIQLANDI</b> (Sotuvchi: {html.escape(seller_name)})"
                    await callback.message.edit_text(new_text, reply_markup=None)
                    await callback.answer("Buyurtma tasdiqlandi va ombor qoldig'i yangilandi!", show_alert=True)
                else:
                    await callback.answer("❌ Xatolik: Buyurtmani tasdiqlab bo'lmadi.", show_alert=True)
    except Exception as e:
        print("Confirm API xatosi:", e)
        await callback.answer("⚠️ Server bilan bog'lanishda xatolik!", show_alert=True)


# ---------------- WEBHOOK ISHGA TUSHIRISH ----------------
async def on_startup(bot: Bot):
    await bot.set_webhook(f"{BOT_WEBHOOK_URL}{WEBHOOK_PATH}")


def main():
    dp.startup.register(on_startup)
    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path=WEBHOOK_PATH)
    # UptimeRobot ping qilishi uchun (Render uyquga ketmasligi uchun)
    app.router.add_get("/", lambda request: web.Response(text="Barchinoy Boutique Bot ishlayapti!"))
    setup_application(app, dp, bot=bot)
    port = int(os.environ.get("PORT", 8080))
    web.run_app(app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
    main()
